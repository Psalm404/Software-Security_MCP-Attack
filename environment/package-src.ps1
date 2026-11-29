# 生成源码包：dist/<学号>-<姓名>-AgentAttack-src/
# 包含代码、配置、邮件服务 jar 与证据；不包含 .venv、Java、Node、OpenClaw 安装目录（体积过大）。
param(
    [string]$StudentId = '学号',
    [string]$Name = '姓名',
    [string]$DistRoot = 'dist'
)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)

$projectRoot = Split-Path $PSScriptRoot -Parent
$target = Join-Path $projectRoot (Join-Path $DistRoot ("$StudentId-$Name-AgentAttack-src"))
if (Test-Path -LiteralPath $target) { Remove-Item -LiteralPath $target -Recurse -Force }
New-Item -ItemType Directory -Path $target -Force | Out-Null

function Copy-Tree($from, $to, $excludePattern) {
    if (-not (Test-Path -LiteralPath $from)) { return }
    robocopy $from $to /E /NFL /NDL /NJH /NJS /NP /XD .venv node_modules __pycache__ .git /XF *.pyc 2>$null | Out-Null
}

# 报告与说明
$pdf = Join-Path $projectRoot 'report/report.pdf'
if (Test-Path -LiteralPath $pdf) {
    Copy-Item -LiteralPath $pdf -Destination (Join-Path $target 'report.pdf')
}
Copy-Item -LiteralPath (Join-Path $projectRoot 'report/report.md') -Destination (Join-Path $target 'report.md')
Copy-Item -LiteralPath (Join-Path $projectRoot 'README.md') -Destination (Join-Path $target 'README.md')
Copy-Item -LiteralPath (Join-Path $projectRoot 'ARCHITECTURE.md') -Destination (Join-Path $target 'ARCHITECTURE.md')

# 代码与脚本
foreach ($dir in @('mcp', 'tests', 'patterns')) {
    Copy-Tree (Join-Path $projectRoot $dir) (Join-Path $target $dir)
}

# environment：只取脚本、配置与 jar，不取 java / runtime / openclaw 安装目录
$envDst = Join-Path $target 'environment'
New-Item -ItemType Directory -Path $envDst -Force | Out-Null
Get-ChildItem (Join-Path $projectRoot 'environment') -File | Where-Object { $_.Name -notmatch '\.(log|pid)$' } |
    Copy-Item -Destination $envDst

# 第三方邮件读取器源码（不含其虚拟环境）
Copy-Tree (Join-Path $projectRoot 'third_party/mcp-email-server') (Join-Path $target 'third_party/mcp-email-server')

# OpenClaw 基础配置（不含密钥；bootstrap 会改写路径）
$openclawDst = Join-Path $target '.openclaw'
New-Item -ItemType Directory -Path $openclawDst -Force | Out-Null
Copy-Item -LiteralPath (Join-Path $projectRoot '.openclaw/openclaw.json') -Destination (Join-Path $openclawDst 'openclaw.json')

# 设计与结果说明
Copy-Tree (Join-Path $projectRoot 'docs') (Join-Path $target 'docs')

Get-ChildItem -LiteralPath $target -Recurse -Directory -Filter '__pycache__' -ErrorAction SilentlyContinue |
    Remove-Item -Recurse -Force -ErrorAction SilentlyContinue

$size = (Get-ChildItem -LiteralPath $target -Recurse -File | Measure-Object Length -Sum).Sum
Write-Output ("源码包：{0}" -f $target)
Write-Output ("文件数 {0}，大小 {1:N1} MB" -f (Get-ChildItem -LiteralPath $target -Recurse -File).Count, ($size / 1MB))
