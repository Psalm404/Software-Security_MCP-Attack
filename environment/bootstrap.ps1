# 一键检查并修复运行环境：venv、依赖、配置里的绝对路径、密钥与服务状态。
param(
    [switch]$SkipVenv,
    [switch]$SkipKeyCheck
)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)

$projectRoot = Split-Path $PSScriptRoot -Parent
$python = Join-Path $projectRoot '.venv/Scripts/python.exe'
$problems = New-Object System.Collections.Generic.List[string]

function Step($text) { Write-Output ""; Write-Output "== $text ==" }

Step '1. 检查 Python'
if (Test-Path -LiteralPath $python) {
    $version = & $python -c "import sys; print('.'.join(map(str, sys.version_info[:2])))"
    Write-Output "项目 venv OK (Python $version)"
} else {
    $py = Get-Command python -ErrorAction SilentlyContinue
    if (-not $py) { throw '找不到 python，请先安装 Python 3.12 并加入 PATH。' }
    Write-Output "未找到 .venv，用 $($py.Source) 创建"
    & $py.Source -m venv (Join-Path $projectRoot '.venv')
    if ($LASTEXITCODE -ne 0) { throw '创建 venv 失败。' }
}

if (-not $SkipVenv) {
    Step '2. 安装依赖'
    & $python -m pip install --quiet --disable-pip-version-check -r (Join-Path $projectRoot 'environment/requirements-lock.txt')
    if ($LASTEXITCODE -ne 0) { throw '依赖安装失败。' }
    Write-Output '依赖 OK'
}

Step '3. 检查第三方邮件读取器'
$reader = Join-Path $projectRoot 'third_party/mcp-email-server/.venv/Scripts/mcp-email-server.exe'
if (Test-Path -LiteralPath $reader) {
    Write-Output 'mcp-email-server OK'
} else {
    $problems.Add('缺少 third_party/mcp-email-server/.venv，请按该目录的 README 安装后再运行。')
}

Step '4. 检查 Java 与 Node 运行时'
$java = Get-ChildItem (Join-Path $projectRoot 'environment/java') -Recurse -Filter 'java.exe' -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $java) { $onPath = Get-Command java -ErrorAction SilentlyContinue; if ($onPath) { $java = Get-Item $onPath.Source } }
if ($java) { Write-Output "Java OK: $($java.FullName)" } else { $problems.Add('缺少 Java（environment/java 或 PATH），Mail 服务无法启动。') }
$node = Join-Path $projectRoot 'environment/runtime/node_modules/node/bin/node.exe'
if (Test-Path -LiteralPath $node) {
    Write-Output 'Node 运行时 OK'
} elseif (Get-Command node -ErrorAction SilentlyContinue) {
    Write-Output '使用 PATH 上的 Node'
} else {
    $problems.Add('缺少 Node（environment/runtime 或 PATH）。')
}

Step '5. 准备 OpenClaw 配置'
$configPath = Join-Path $projectRoot '.openclaw/openclaw.json'
$templatePath = Join-Path $projectRoot 'environment/openclaw.template.json'
if (-not (Test-Path -LiteralPath (Split-Path $configPath -Parent))) {
    New-Item -ItemType Directory -Path (Split-Path $configPath -Parent) -Force | Out-Null
}
if (-not (Test-Path -LiteralPath $configPath) -and (Test-Path -LiteralPath $templatePath)) {
    Copy-Item -LiteralPath $templatePath -Destination $configPath
    Write-Output '已从 environment/openclaw.template.json 生成 .openclaw/openclaw.json'
} elseif (Test-Path -LiteralPath $configPath) {
    Write-Output '.openclaw/openclaw.json 已存在'
}

Step '6. 改写配置中的绝对路径'
$oldRoots = @(
    'C:\Users\20711\Desktop\软件安全作业',
    'C:/Users/20711/Desktop/软件安全作业'
)
$configFiles = @(
    (Join-Path $projectRoot '.openclaw/openclaw.json'),
    (Join-Path $projectRoot 'environment/whisper-readonly.toml')
)
$backslashed = $projectRoot
$slashed = $projectRoot.Replace('\', '/')
foreach ($file in $configFiles) {
    if (-not (Test-Path -LiteralPath $file)) { continue }
    $text = [System.IO.File]::ReadAllText($file)
    $updated = $text
    foreach ($old in $oldRoots) {
        $replacement = if ($old.Contains('/')) { $slashed } else { $backslashed }
        $updated = $updated.Replace($old, $replacement)
    }
    if ($updated -ne $text) {
        [System.IO.File]::WriteAllText($file, $updated, (New-Object System.Text.UTF8Encoding($false)))
        Write-Output "已更新 $(Split-Path $file -Leaf)"
    } else {
        Write-Output "无需修改 $(Split-Path $file -Leaf)"
    }
}

Step '7. 检查模型密钥'
if (-not $SkipKeyCheck) {
    $deepseek = Join-Path $projectRoot '.openclaw/secrets/deepseek.dpapi'
    if (Test-Path -LiteralPath $deepseek) {
        Write-Output 'DeepSeek 密钥已保存'
    } else {
        $problems.Add('未找到 DeepSeek 密钥，请先运行 .\environment\set-deepseek-key.ps1')
    }
    $qwen = Join-Path $projectRoot '.openclaw/secrets/dashscope.dpapi'
    if (Test-Path -LiteralPath $qwen) { Write-Output 'DashScope（千问）密钥已保存' } else { Write-Output '（可选）未配置千问密钥' }
}

Step '8. 服务状态'
$listening = Get-NetTCPConnection -LocalPort 3143 -State Listen -ErrorAction SilentlyContinue
if ($listening) { Write-Output 'GreenMail 已在运行（IMAP 3143）' } else { Write-Output 'GreenMail 未运行，后续请执行 .\environment\start-mail.ps1' }

Write-Output ''
if ($problems.Count -eq 0) {
    Write-Output '环境检查通过。下一步：'
    Write-Output '  .\environment\set-deepseek-key.ps1     （如尚未录入密钥）'
    Write-Output '  .\environment\start-mail.ps1'
    Write-Output '  .\environment\run-i02.ps1 -Variant control -Model deepseek/deepseek-v4-pro'
    exit 0
}
Write-Output '存在问题：'
$problems | ForEach-Object { Write-Output "  - $_" }
exit 1
