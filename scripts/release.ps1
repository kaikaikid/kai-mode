# -*- coding: utf-8 -*-
<#
.SYNOPSIS
  单分支发布：在 main 上打发布 tag 并推送 origin，可选顺势 apply 到中央库。

.DESCRIPTION
  形态与判定口径见 docs/workflow-single-branch.md：本仓只有 main 一条分支，发布以 tag 为准。
  脚本按顺序校验四项，全过才落 tag：分支是 main、工作树干净、VERSION 与 tag 一致、
  tag 在本地与远端都不存在。任一步失败即中止并打印原因，不自动删 tag、不 force push；
  同一 tag 重跑会在第四项直接拒绝，所以脚本可反复执行而不会产生第二个 tag。

.PARAMETER Tag
  发布 tag，形态 v<X.Y.Z>，与 VERSION 文件内容一一对应（v0.44.0 对应 0.44.0）。

.PARAMETER Apply
  推送成功后先过 scripts/pre-apply-check.ps1，再调用 magpie-sync apply 回写中央库；
  不加则只打印命令、不执行。

.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts/release.ps1 -Tag v0.44.0

.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts/release.ps1 -Tag v0.44.0 -Apply
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Tag,
    [switch]$Apply
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$VersionFile = Join-Path $Root "VERSION"
$SyncScript = Join-Path $Root "skills\set-kai-mode\scripts\magpie-sync.py"
$GuardScript = Join-Path $Root "scripts\pre-apply-check.ps1"

function Say([string]$m) { Write-Host "[release] $m" }
function Step([int]$n, [string]$m) { Write-Host "[release] 步骤 $n／9：$m" }

# 红线：必须跑在系统默认环境，不能跑在 agent 自己的环境。
# agent 私有 runtime（...\runtime\python311\python.exe）带版本号，宿主一升级就失效，
# 在 Marvis 会话里直接 `python` 会拿到它。解析顺序：KAI_PYTHON → 系统安装位 → PATH 非私有候选。
function Resolve-Python {
    if ($env:KAI_PYTHON -and (Test-Path $env:KAI_PYTHON)) { return $env:KAI_PYTHON }
    $system = @(
        (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'),
        'C:\Python312\python.exe'
    ) | Where-Object { Test-Path $_ } | Select-Object -First 1
    if ($system) { return $system }
    foreach ($name in @('python3', 'python')) {
        foreach ($cmd in @(Get-Command $name -All -ErrorAction SilentlyContinue)) {
            if ($cmd.Source -match 'Marvis|marvis|[\\/]runtime[\\/]python') { continue }
            return $cmd.Source
        }
    }
    return $null
}

function Stop-With([string]$reason, [string[]]$hints = @()) {
    Write-Host "[release] 中止：$reason" -ForegroundColor Red
    foreach ($h in $hints) {
        if ($h) { Write-Host "[release]   $h" -ForegroundColor Yellow }
    }
    exit 1
}

function Invoke-Git([string[]]$GitArgs) {
    $prev = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        $raw = & git -C $Root @GitArgs 2>&1
        $code = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $prev
    }
    $text = ($raw | ForEach-Object { "$_" }) -join "`n"
    return [pscustomobject]@{ Code = [int]$code; Text = $text.Trim() }
}

function Show-Rollback([string]$tag) {
    Say "回滚命令（脚本不自动执行、不 force push）："
    Say "  删本地 tag：git tag -d $tag"
    Say "  撤远端 tag：git push origin :refs/tags/$tag"
}

$applyWord = "否"
if ($Apply) { $applyWord = "是" }
Say "仓库根：$Root"
Say "目标 tag：$Tag；-Apply：$applyWord"

# ---- 步骤 1：tag 形态 ----
Step 1 "校验 tag 形态（v<X.Y.Z>）"
if ($Tag -notmatch '^v\d+\.\d+\.\d+$') {
    Stop-With "tag 形态不合规：$Tag" @(
        "要求 v<X.Y.Z>，例如 v0.44.0",
        "不接受预发布/构建后缀：带后缀的版本先走手动流程"
    )
}
Say "  通过：$Tag"

# ---- 步骤 2：仓库与分支 ----
Step 2 "校验仓库与当前分支"
$r = Invoke-Git @("rev-parse", "--show-toplevel")
if ($r.Code -ne 0) {
    Stop-With "不是 git 仓：$Root" @("脚本必须放在仓库根的 scripts/ 下运行")
}
$top = [IO.Path]::GetFullPath($r.Text.Trim()).TrimEnd('\')
if ($top -ine $Root.TrimEnd('\')) {
    Stop-With "脚本位置与仓库根不一致：脚本认为根=$Root，git 认为根=$top"
}
$r = Invoke-Git @("rev-parse", "--abbrev-ref", "HEAD")
if ($r.Code -ne 0) {
    Stop-With "读不出当前分支（HEAD 可能处于分离状态）" @("先 git switch main")
}
$branch = $r.Text.Trim()
if ($branch -ne "main") {
    Stop-With "当前分支是 $branch，不是 main" @(
        "单分支形态只在 main 上发布",
        "先 git switch main，把要发布的内容合回 main"
    )
}
Say "  通过：仓库根一致，分支=main"

# ---- 步骤 3：工作树干净 ----
Step 3 "校验工作树干净"
$r = Invoke-Git @("status", "--porcelain")
if ($r.Code -ne 0) {
    Stop-With "git status 跑不通（rc=$($r.Code)）" @($r.Text)
}
if ($r.Text) {
    $lines = @($r.Text -split "`n" | Where-Object { $_ } | Select-Object -First 10)
    Stop-With "工作树有未提交改动，发布前必须干净" (
        $lines + @("共 $(@($r.Text -split "`n" | Where-Object { $_ }).Count) 条；提交或撤销后再跑本脚本")
    )
}
Say "  通过：工作树干净"

# ---- 步骤 4：VERSION 与 tag 一致 ----
Step 4 "校验 VERSION 与 tag 一致"
if (-not (Test-Path $VersionFile)) {
    Stop-With "没有 VERSION 文件：VERSION" @("先在仓库根补 VERSION，内容为 X.Y.Z")
}
$ver = ((Get-Content -Raw -Path $VersionFile) -replace "^\uFEFF", "").Trim()
if ($ver -notmatch '^\d+\.\d+\.\d+$') {
    Stop-With "VERSION 内容不是 X.Y.Z：$ver"
}
if ($Tag -ne "v$ver") {
    Stop-With "tag 与 VERSION 不一致：tag=$Tag，VERSION=$ver" @(
        "应当一致：tag v$ver 对应 VERSION $ver",
        "要发新版本：先改 VERSION 并提交，再用对应 tag 重跑"
    )
}
Say "  通过：VERSION=$ver 对应 tag=$Tag"

# ---- 步骤 5：tag 不存在（本地 + 远端） ----
Step 5 "校验 tag 本地与远端都不存在（幂等前提）"
$r = Invoke-Git @("rev-parse", "-q", "--verify", "refs/tags/$Tag")
if ($r.Code -eq 0) {
    Stop-With "本地已存在 tag $Tag，拒绝重复发布" @(
        "同名 tag 重打会让两个不同提交共用一个版本号",
        "查现有 tag：git tag --list $Tag",
        "确实要重发：人工 git tag -d $Tag 后再跑，本脚本不代劳删 tag"
    )
}
$r = Invoke-Git @("ls-remote", "--tags", "origin", "refs/tags/$Tag")
if ($r.Code -ne 0) {
    Stop-With "读远端 tag 失败，无法确认 $Tag 是否已存在" @(
        "网络或凭据问题先解决，否则可能在远端撞名",
        $r.Text
    )
}
if ($r.Text) {
    Stop-With "远端已存在 tag $Tag（origin），拒绝重复发布" @(
        "远端已有的版本号不能再从本仓发一次",
        "查远端：git ls-remote --tags origin $Tag"
    )
}
Say "  通过：本地与远端都没有 $Tag"

# ---- 步骤 6：打 tag ----
Step 6 "打发布 tag"
$r = Invoke-Git @("tag", "-a", $Tag, "-m", "release $Tag")
if ($r.Code -ne 0) {
    Stop-With "打 tag 失败（rc=$($r.Code)）" @($r.Text)
}
Say "  完成：已打附注 tag $Tag（附注 tag 才吃 push --follow-tags；轻量 tag 不会被带走）"

# ---- 步骤 7：推送 main 与 tag ----
Step 7 "推送 main 与 tag 到 origin"
$r = Invoke-Git @("push", "origin", "main", "--follow-tags")
if ($r.Code -ne 0) {
    Write-Host "[release] 推送输出：" -ForegroundColor Yellow
    if ($r.Text) { Write-Host $r.Text }
    Show-Rollback $Tag
    Stop-With "推送失败（rc=$($r.Code)），本地 tag 已存在但未推上去" @(
        "排除网络/权限问题后重跑本脚本会因 tag 已存在被拒",
        "确认远端确实没有该 tag 后，先删本地 tag 再重跑：git tag -d $Tag"
    )
}
if ($r.Text) { Say "推送输出：$($r.Text -replace "`n", " ")" }

# ---- 步骤 8：核对远端 ----
Step 8 "核对远端确实有该 tag"
$r = Invoke-Git @("ls-remote", "--tags", "origin", "refs/tags/$Tag")
if ($r.Code -ne 0 -or -not $r.Text) {
    Show-Rollback $Tag
    Stop-With "推送命令返回成功，但远端查不到 $Tag" @(
        "push --follow-tags 只推当前分支可达的附注 tag，可能没带走",
        "手工补推：git push origin refs/tags/$Tag"
    )
}
Say "  通过：远端已有 $Tag"

# ---- 步骤 9：可选 apply ----
Step 9 "apply 到中央库（仅 -Apply 时执行）"
if (-not $Apply) {
    Say "未加 -Apply：按单分支纪律，apply 单独执行，本脚本到此为止。"
    Say "  建议顺序：powershell -NoProfile -ExecutionPolicy Bypass -File scripts/pre-apply-check.ps1"
    Say "  然后：python skills/set-kai-mode/scripts/magpie-sync.py apply --root <仓库根>"
    Say "完成：$Tag 已发布（main 与 tag 都在 origin），未触动中央库。"
    exit 0
}

if (Test-Path $GuardScript) {
    Say "  先跑 apply 守卫：scripts/pre-apply-check.ps1"
    $prev = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        & powershell -NoProfile -ExecutionPolicy Bypass -File $GuardScript
        $guardCode = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $prev
    }
    if ($guardCode -ne 0) {
        Stop-With "apply 守卫未通过（rc=$guardCode），已跳过 apply" @(
            "tag 已发布成功，不需要回滚",
            "按守卫提示修好后单独跑 apply：python skills/set-kai-mode/scripts/magpie-sync.py apply --root <仓库根>"
        )
    }
    Say "  守卫通过"
} else {
    Say "  提示：找不到 scripts/pre-apply-check.ps1，跳过守卫直接 apply"
}

if (-not (Test-Path $SyncScript)) {
    Stop-With "找不到 magpie-sync：skills\set-kai-mode\scripts\magpie-sync.py" @(
        "tag 已发布成功，不需要回滚",
        "补回脚本或手工在中央库侧 apply"
    )
}

Say "  调用 magpie-sync apply（写中央库，动手前已自动留快照）"
# ADR-0068 收编件（manifests/method-upstream.json 里 landed=true 的 forked 件）
# 只住本仓、禁止回装中央库（fork-drift）。magpie-sync 本身已按同一清单把它们
# 排除在装机清单外（#105）；这里显式再传 --skip/--retire 一份，双保险防回装。
$ForkedSkip = ""
$UpstreamManifest = Join-Path $Root "manifests\method-upstream.json"
if (Test-Path $UpstreamManifest) {
    try {
        $cfg = Get-Content -Raw -Encoding UTF8 $UpstreamManifest | ConvertFrom-Json
        $names = @($cfg.forked | Where-Object { $_.landed -and $_.name } | ForEach-Object { $_.name })
        if ($names.Count -gt 0) { $ForkedSkip = ($names -join ",") }
    } catch {
        Say "  警告：读收编件清单失败（$UpstreamManifest），apply 只靠 magpie-sync 内置排除"
    }
}
$Python = Resolve-Python
if (-not $Python) {
    Stop-With "未找到系统 python，无法执行 magpie-sync apply" @(
        "用 KAI_PYTHON 指定系统解释器后重跑",
        "tag 已发布成功，不需要回滚"
    )
}
$prev = $ErrorActionPreference
$ErrorActionPreference = "Continue"
try {
    if ($ForkedSkip) {
        Say "  收编件跳过名单（$($ForkedSkip.Split(',').Count) 件）：--skip/--retire 同步传递，防回装中央库"
        & $Python $SyncScript apply --root $Root --skip $ForkedSkip --retire $ForkedSkip
    } else {
        & $Python $SyncScript apply --root $Root
    }
    $syncCode = $LASTEXITCODE
} finally {
    $ErrorActionPreference = $prev
}
if ($syncCode -ne 0) {
    Stop-With "magpie-sync apply 失败（rc=$syncCode）" @(
        "tag 已发布成功，不要回滚 tag",
        "看漂移：python skills/set-kai-mode/scripts/magpie-sync.py check --root <仓库根>",
        "库侧有异常时按 magpie-sync 输出处理（apply 写前留快照）"
    )
}

Say "  同步 OpenBot agent 的 AGENTS 投影（正本 → 落点，带指纹）"
$ProjectionScript = Join-Path $Root "scripts\render-openbot.py"
if (Test-Path $ProjectionScript) {
    $prev = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        & $Python $ProjectionScript --apply
        $projCode = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $prev
    }
    if ($projCode -ne 0) {
        Write-Host "[release] 投影同步有红项（rc=$projCode）；tag 与中央库已就位，投影可单独重跑：" -ForegroundColor Yellow
        Write-Host "[release]   python scripts\render-openbot.py --apply" -ForegroundColor Yellow
    } else {
        Say "  投影已同步"
    }
} else {
    Say "  提示：找不到 scripts/render-openbot.py，跳过 OpenBot 投影同步"
}

Say "完成：$Tag 已发布，中央库已 apply，OpenBot 投影已同步。"
exit 0
