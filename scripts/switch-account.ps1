<#
.SYNOPSIS
    在同一个目录内切换 GitHub 账号（5 个账号轮流提交）。

.DESCRIPTION
    默认模式：切换提交身份 + 把 origin 指向该账号的 SSH 别名 + 记录当前账号供守卫校验。
    使用 -IdentityOnly 时只切换提交身份，origin 保持不变（继续用现有 HTTPS 凭据推送）。

    首次使用前只需填写下面的 $Accounts 表；仓库地址会从 origin 自动读取。

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\switch-account.ps1 u3

.EXAMPLE
    switch u1 -IdentityOnly
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [ValidateSet('u1', 'u2', 'u3', 'u4', 'u5')]
    [string]$Account,

    # 工作区有未提交的已跟踪改动时仍强制切换
    [switch]$Force,

    # 只切换提交身份，不修改 origin
    [switch]$IdentityOnly
)

$ErrorActionPreference = 'Stop'

# ==================== 只改这里：5 个账号 ====================
$Accounts = @{
    u1 = @{ Name = 'luyating';    Email = '2330574870@qq.com'; Host = 'github-u1'; Branch = 'chore/scaffold,feature/luyating' }
    u2 = @{ Name = 'wangziyi';    Email = '2567440927@qq.com'; Host = 'github-u2'; Branch = 'feature/wangziyi' }
    u3 = @{ Name = 'zhangjiping'; Email = '874593031@qq.com';  Host = 'github-u3'; Branch = 'feature/zhangjiping' }
    u4 = @{ Name = 'yuziting';    Email = '1427186823@qq.com'; Host = 'github-u4'; Branch = 'feature/yuziting' }
    u5 = @{ Name = 'houwei';      Email = '3363526491@qq.com'; Host = 'github-u5'; Branch = 'feature/houwei' }
}

# 文件归属：每个账号只能提交自己功能相关的文件（逗号分隔，支持通配符）
$Paths = @{
    u1 = 'README.md,.gitignore,.gitattributes,switch.cmd,docs/*,scripts/*,.githooks/*,backend/app/__init__.py,backend/app/config.py,backend/app/extensions.py,backend/app/api/__init__.py,backend/app/api/health.py,backend/app/models/__init__.py,backend/app/services/__init__.py,backend/run.py,backend/requirements.txt,backend/pytest.ini,backend/.env.example,backend/migrations/*,backend/tests/__init__.py,backend/tests/conftest.py,backend/app/api/health.py,backend/app/api/auth.py,backend/app/models/user.py,backend/app/services/auth.py,backend/tests/test_auth*,backend/app/api/template*,backend/app/api/item*,backend/app/services/template*,backend/app/services/item*,backend/app/models/template*,backend/tests/test_template*,backend/tests/test_item*,frontend/package.json,frontend/pnpm-lock.yaml,frontend/pnpm-workspace.yaml,frontend/vite.config.*,frontend/index.html,frontend/src/main.js,frontend/src/App.vue,frontend/src/stores/*,frontend/src/components/*,frontend/src/layout/*,frontend/src/styles/*,frontend/src/utils/*,frontend/src/api/request.js,frontend/src/api/auth*,frontend/src/views/Forbidden.vue,frontend/src/views/login/*,frontend/src/router/index.js,frontend/src/router/template*,frontend/src/router/item*,frontend/src/api/template*,frontend/src/api/item*,frontend/src/views/template/*,frontend/src/views/item/*'
    u2 = 'backend/app/api/report*,backend/app/services/extract*,backend/app/services/generate*,backend/app/models/business*,backend/app/models/report*,backend/app/seeds/*,backend/tests/test_extract*,backend/tests/test_generate*,backend/tests/test_report*,frontend/src/router/report*,frontend/src/api/report*,frontend/src/views/report/*'
    u3 = 'backend/app/api/rule*,backend/app/api/task*,backend/app/services/validate*,backend/app/services/rectif*,backend/app/models/rule*,backend/app/models/task*,backend/app/models/issue*,backend/tests/test_rule*,backend/tests/test_validate*,backend/tests/test_task*,frontend/src/router/rule*,frontend/src/router/task*,frontend/src/api/rule*,frontend/src/api/task*,frontend/src/views/rule/*,frontend/src/views/task/*'
    u4 = 'backend/app/api/version*,backend/app/api/submission*,backend/app/services/workflow*,backend/app/services/receipt*,backend/app/models/workflow*,backend/app/models/version*,backend/app/models/approval*,backend/app/models/submission*,backend/app/models/receipt*,backend/tests/test_version*,backend/tests/test_workflow*,backend/tests/test_receipt*,frontend/src/router/approval*,frontend/src/api/version*,frontend/src/api/approval*,frontend/src/api/submission*,frontend/src/views/approval/*'
    u5 = 'backend/app/api/audit*,backend/app/api/export*,backend/app/services/audit*,backend/app/services/export*,backend/app/models/audit*,backend/app/models/lineage*,backend/app/models/export*,backend/tests/test_audit*,backend/tests/test_lineage*,backend/tests/test_export*,frontend/src/router/audit*,frontend/src/api/audit*,frontend/src/api/export*,frontend/src/views/audit/*'
}
# ==========================================================

$RepoPath = Split-Path -Parent $PSScriptRoot

if (-not (Test-Path (Join-Path $RepoPath '.git'))) {
    throw "不是 Git 仓库：$RepoPath（请先执行 git init）"
}

$unset = @($Accounts.GetEnumerator() | Where-Object { $_.Value.Email -like '*@example.com' })
if ($unset.Count -gt 0) {
    throw '请先编辑 scripts\switch-account.ps1，把 $Accounts 表里的姓名、邮箱、SSH 别名改成 5 个真实账号。'
}

$unnamed = @($Accounts.GetEnumerator() | Where-Object { $_.Value.Name -match '^账号\d+$' })
if ($unnamed.Count -gt 0) {
    throw '请把 $Accounts 表里的 Name 改成成员的真实姓名或 GitHub 用户名（不能留空或使用占位名）。'
}

# 从 origin 自动推导仓库路径，兼容 https:// 与 git@别名: 两种地址
$origin = & git -C $RepoPath remote get-url origin 2>$null
if (-not $origin) {
    throw '当前仓库没有 origin 远程，请先执行：git remote add origin <仓库地址>'
}
$RepoSlug = $origin.Trim() -replace '^git@[^:]+:', '' -replace '^https?://[^/]+/', '' -replace '\.git$', ''
if ($RepoSlug -notmatch '^[^/\\]+/[^/\\]+$') {
    throw "无法从 origin 解析出仓库路径：$origin（期望形如 owner/repo 的 GitHub 地址）"
}

$target = $Accounts[$Account]
Push-Location $RepoPath

try {
    $status = @(git status --porcelain)
    $changed = @($status | Where-Object { $_ -notmatch '^\?\?' })
    $untracked = @($status | Where-Object { $_ -match '^\?\?' })

    if ($changed.Count -gt 0 -and -not $Force) {
        Write-Host '工作区有未提交的改动，先提交或 stash 再切换：' -ForegroundColor Yellow
        $changed | ForEach-Object { Write-Host "  $_" }
        Write-Host '确认这些改动属于新账号时，加 -Force 强制切换。' -ForegroundColor Yellow
        exit 1
    }
    if ($untracked.Count -gt 0) {
        Write-Host "提示：工作区有 $($untracked.Count) 个未跟踪文件，切换账号不会影响它们。" -ForegroundColor DarkYellow
    }

    git config --local user.name  $target.Name
    git config --local user.email $target.Email

    if ($IdentityOnly) {
        $accountHost = ''
        Write-Host "保留现有远程：$(git remote get-url origin)" -ForegroundColor DarkYellow
    }
    else {
        $accountHost = $target.Host
        $remoteUrl = "git@$($target.Host):$RepoSlug.git"
        $remotes = @(git remote)
        if ($remotes -contains 'origin') {
            git remote set-url origin $remoteUrl
        }
        else {
            git remote add origin $remoteUrl
        }
    }

    # 统一使用仓库内的钩子目录，守卫每次提交和推送
    git config --local core.hooksPath .githooks

    # 记录当前账号：SSH 别名|邮箱|允许的分支|允许的文件路径，供 .githooks 校验
    $gitDir = (git rev-parse --git-dir).Trim()
    Set-Content -LiteralPath (Join-Path $gitDir 'current-account') `
        -Value "$accountHost|$($target.Email)|$($target.Branch)|$($Paths[$Account])" -Encoding ascii

    Write-Host ''
    Write-Host "当前账号：$($target.Name) <$($target.Email)>" -ForegroundColor Green
    Write-Host "提交身份：$(git config user.name) <$(git config user.email)>"
    Write-Host "推送远端：$(git remote get-url origin)"
    Write-Host "允许分支：$($target.Branch)"
    Write-Host ''

    if (-not $IdentityOnly) {
        # 验证 SSH 是否可用；失败不影响切换，只做提示
        $sshText = (& cmd /c "ssh -o BatchMode=yes -o StrictHostKeyChecking=accept-new -T git@$accountHost 2>&1" | Out-String)
        if ($sshText -match 'successfully authenticated') {
            Write-Host "SSH 验证通过：$($sshText.Trim())" -ForegroundColor Green
        }
        else {
            Write-Warning 'SSH 验证未通过：账号已切换，但推送前请检查 ~/.ssh/config 与公钥。'
            Write-Host $sshText.Trim() -ForegroundColor DarkYellow
        }
    }
}
finally {
    Pop-Location
}

exit 0
