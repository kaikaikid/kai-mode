# -*- coding: utf-8 -*-
<#
.SYNOPSIS
  apply 前守卫：工作树干净、HEAD 已有 tag、VERSION 与最近 tag 一致，三项全过才允许 apply。

.DESCRIPTION
  只读：只跑 git 查询与读 VERSION，不改文件、不建文件、不碰中央库。
  三项逐条打印，任一不满足退出码 1；全过退出码 0。
  为什么需要它：apply 会把仓内技能写进宿主中央库，未打 tag 的 HEAD 一旦 apply，
  宿主侧那份载荷就无法用 tag 追回。口径见 docs/workflow-single-branch.md。

.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts/pre-apply-check.ps1
#>
[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$VersionFile = Join-Path $Root "VERSION"

function Say([string]$m) { Write-Host "[pre-apply] $m" }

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

$problems = 0
$headTag = ""
Say "仓库根：$Root"

Say "检查 1／3：工作树必须干净"
$r = Invoke-Git @("status", "--porcelain")
if ($r.Code -ne 0) {
    Say "  失败：git status 跑不通（rc=$($r.Code)）"
    $problems++
} elseif ($r.Text) {
    Say "  失败：有未提交改动。apply 必须基于已提交、已发布的快照"
    @($r.Text -split "`n" | Where-Object { $_ } | Select-Object -First 10) | ForEach-Object { Say "    $_" }
    $problems++
} else {
    Say "  通过：工作树干净"
}

Say "检查 2／3：HEAD 必须已有 tag（发布先于 apply）"
$r = Invoke-Git @("describe", "--exact-match", "--tags", "HEAD")
if ($r.Code -ne 0) {
    Say "  失败：HEAD 没有 tag，说明当前提交还没发布"
    Say "    先发布：powershell -NoProfile -ExecutionPolicy Bypass -File scripts/release.ps1 -Tag v<X.Y.Z>"
    $problems++
} else {
    $headTag = $r.Text.Trim()
    Say "  通过：HEAD 的 tag 是 $headTag"
}

Say "检查 3／3：VERSION 必须与最近 tag 一致"
if (-not $headTag) {
    Say "  失败：拿不到 HEAD 的 tag（检查 2 已红），无法比对"
    $problems++
} elseif (-not (Test-Path $VersionFile)) {
    Say "  失败：没有 VERSION 文件"
    $problems++
} else {
    $ver = ((Get-Content -Raw -Path $VersionFile) -replace "^\uFEFF", "").Trim()
    if ($ver -notmatch '^\d+\.\d+\.\d+$') {
        Say "  失败：VERSION 内容不是 X.Y.Z：$ver"
        $problems++
    } elseif ($headTag -ne "v$ver") {
        Say "  失败：VERSION=$ver 与最近 tag $headTag 不一致（应为 v$ver）"
        $problems++
    } else {
        Say "  通过：VERSION=$ver 对应 tag=$headTag"
    }
}

if ($problems -gt 0) {
    Say "结论：$problems 项未通过，退出码 1，不要 apply"
    exit 1
}
Say "结论：三项全过，可以 apply"
Say "  命令：python core/skills/set-kai-mode/scripts/magpie-sync.py apply --root <仓库根>"
exit 0
