# -*- coding: utf-8 -*-
<#
.SYNOPSIS
  apply 前守卫：工作树干净、HEAD 已有 tag、VERSION 与最近 tag 一致、目标端点未被 trails 否决，四项全过才允许 apply。

.DESCRIPTION
  只读：只跑 git 查询、读 VERSION、跑 trails 闸门（只读账本），不改文件、不建文件、不写中央库。
  四项逐条打印，1-3 项任一不满足退出码 1；第 4 项拦下退出码 3；全过退出码 0。
  第 4 项默认只报不拦：试点期先看误伤率，加 -EnforceTrailGate 才真拦。
  为什么需要它：apply 会把仓内技能写进宿主中央库，未打 tag 的 HEAD 一旦 apply，
  宿主侧那份载荷就无法用 tag 追回。口径见 docs/workflow-single-branch.md。

.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts/pre-apply-check.ps1
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts/pre-apply-check.ps1 -TrailTarget svc-quota
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts/pre-apply-check.ps1 -TrailTarget svc-quota -EnforceTrailGate
#>
[CmdletBinding()]
param(
    # 目标端点 slug：给了才查第 4 项（gate 是按端点判的，泛 apply 没有单一端点）
    [string]$TrailTarget = "",
    # 试点开关：打开后 trails 否决即真拦（退出码 3），否则只报警告
    [switch]$EnforceTrailGate
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$VersionFile = Join-Path $Root "VERSION"

function Say([string]$m) { Write-Host "[pre-apply] $m" }

function Invoke-Git([string[]]$GitArgs) {
    $prev = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    # $LASTEXITCODE 是全局量：函数内写 $LASTEXITCODE=$null 会建局部变量遮蔽全局，
    # 之后读到的永远是局部 null（2026-12-18 v0.59.0 发版实测 rc=-1 误判）。
    # 改为执行后显式读 $global:LASTEXITCODE；命令跑不起来走 catch 置 $null 判 -1。
    $raw = @()
    try {
        $raw = & git -C $Root @GitArgs 2>&1
        $code = $global:LASTEXITCODE
    } catch {
        # 命令找不到是语句级终止错误，不接住会整脚本中止、后面的项一个都不查
        $raw = @("$($_.Exception.Message)")
        $code = $null
    } finally {
        $ErrorActionPreference = $prev
    }
    $text = (($raw | ForEach-Object { "$_" }) -join "`n").Trim()
    if ($null -eq $code) {
        # 取不到退出码＝命令没跑起来。返回 -1，绝不当成 rc=0。
        return [pscustomobject]@{ Code = -1; Text = $text }
    }
    return [pscustomobject]@{ Code = [int]$code; Text = $text }
}

$problems = 0
$headTag = ""
Say "仓库根：$Root"

Say "检查 1／4：工作树必须干净"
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

Say "检查 2／4：HEAD 必须已有 tag（发布先于 apply）"
$r = Invoke-Git @("describe", "--exact-match", "--tags", "HEAD")
if ($r.Code -ne 0) {
    Say "  失败：HEAD 没有 tag，说明当前提交还没发布"
    Say "    先发布：powershell -NoProfile -ExecutionPolicy Bypass -File scripts/release.ps1 -Tag v<X.Y.Z>"
    $problems++
} else {
    $headTag = $r.Text.Trim()
    Say "  通过：HEAD 的 tag 是 $headTag"
}

Say "检查 3／4：VERSION 必须与最近 tag 一致"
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

$gateBlocked = $false
Say "检查 4／4：trails 闸门（已否决的端点不得再被路由）"
$trailsPy = Join-Path $Root "scripts\trails.py"
if (-not (Test-Path $trailsPy)) {
    Say "  跳过：本仓没有 scripts/trails.py"
} elseif (-not $TrailTarget) {
    Say "  跳过：本项按端点判定，未传 -TrailTarget（要查端点：-TrailTarget svc-name）"
} else {
    $prevErr = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    # 同 Invoke-Git：执行后显式读 $global:LASTEXITCODE（局部赋值会遮蔽全局），取不到判失败
    $gateOut = @()
    try {
        $gateOut = & python $trailsPy gate --target $TrailTarget 2>&1
        $gateCodeRaw = $global:LASTEXITCODE
    } catch {
        # python 不在 PATH 时是语句级终止错误：接住并如实报「跑不起来」，不许中止了事
        $gateOut = @("$($_.Exception.Message)")
        $gateCodeRaw = $null
    } finally {
        $ErrorActionPreference = $prevErr
    }
    if ($null -eq $gateCodeRaw) { $gateCode = -1 } else { $gateCode = [int]$gateCodeRaw }
    $gateText = (($gateOut | ForEach-Object { "$_" }) -join " ").Trim()
    if ($gateCode -lt 0) {
        Say "  失败：trails 闸门跑不起来（没取到退出码，python 可能不在 PATH 或被拦）—— $gateText"
        Say "    跑不起来 ≠ 没有否决。修好解释器再 apply，不许当放行用"
        $problems++
    } elseif ($gateCode -eq 3) {
        if ($EnforceTrailGate) {
            Say "  失败：端点 $TrailTarget 被账本否决 —— $gateText"
            Say "    账本判它是死路（x 或分数过低）。换路子，别重试；记错则人工改账本，不要用代码绕"
            $gateBlocked = $true
        } else {
            Say "  警告：端点 $TrailTarget 被账本否决 —— $gateText"
            Say "    当前只报不拦（试点口径）。要真拦加 -EnforceTrailGate"
        }
    } elseif ($gateCode -eq 1) {
        Say "  失败：trails 账本读不出来，闸门无法判定（rc=1）—— $gateText"
        Say "    账本读不到 ≠ 没有否决。先修账本（路径类型／权限／中央库读端），不许当放行用"
        $problems++
    } elseif ($gateCode -ne 0) {
        Say "  失败：trails 闸门异常退出（rc=$gateCode），无法判定 —— $gateText"
        $problems++
    } else {
        Say "  通过：端点 $TrailTarget 未否决 —— $gateText"
    }
}

if ($problems -gt 0) {
    Say "结论：$problems 项未通过，退出码 1，不要 apply"
    exit 1
}
if ($gateBlocked) {
    Say "结论：trails 闸门拦截（端点 $TrailTarget），退出码 3，不要 apply"
    exit 3
}
Say "结论：四项全过，可以 apply"
Say "  命令：python skills/set-kai-mode-home/scripts/magpie-sync.py apply --root <仓库根>"
exit 0
