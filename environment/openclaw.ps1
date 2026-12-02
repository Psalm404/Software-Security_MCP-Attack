# 所有 OpenClaw 状态保留在项目内；只修改当前进程环境。
# 优先使用项目内自带的 Node 与 OpenClaw；缺失时回退到 PATH 上的 node / openclaw。
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$bundledNode = Join-Path $PSScriptRoot 'runtime/node_modules/node/bin/node.exe'
$bundledEntry = Join-Path $PSScriptRoot 'openclaw/node_modules/openclaw/openclaw.mjs'

$nodeExe = $bundledNode
$entry = $bundledEntry
$useGlobalCli = $false
if (-not (Test-Path -LiteralPath $bundledEntry)) {
    $global = Get-Command openclaw -ErrorAction SilentlyContinue
    if (-not $global) { throw 'OpenClaw is not installed: neither environment/openclaw nor a global openclaw CLI was found.' }
    $useGlobalCli = $true
} elseif (-not (Test-Path -LiteralPath $bundledNode)) {
    $nodeCmd = Get-Command node -ErrorAction SilentlyContinue
    if (-not $nodeCmd) { throw 'Node.js is not installed: neither environment/runtime nor a node on PATH was found.' }
    $nodeExe = $nodeCmd.Source
}

$previousPath = $env:Path
$previousState = $env:OPENCLAW_STATE_DIR
$previousConfig = $env:OPENCLAW_CONFIG_PATH
$previousKey = $env:DEEPSEEK_API_KEY
$previousQwenKey = $env:DASHSCOPE_API_KEY
$previousConsoleEncoding = [Console]::OutputEncoding
$previousPipelineEncoding = $OutputEncoding
try {
    $env:OPENCLAW_STATE_DIR = Join-Path $projectRoot '.openclaw'
    $env:OPENCLAW_CONFIG_PATH = Join-Path $projectRoot '.openclaw/openclaw.json'
    if (-not $useGlobalCli) {
        $env:Path = (Split-Path $nodeExe -Parent) + ';' + $env:Path
    }
    $keyFile = Join-Path $projectRoot '.openclaw/secrets/deepseek.dpapi'
    if (Test-Path -LiteralPath $keyFile) {
        $secureKey = ConvertTo-SecureString -String ((Get-Content -LiteralPath $keyFile -Raw).Trim())
        $credential = [System.Net.NetworkCredential]::new('', $secureKey)
        $env:DEEPSEEK_API_KEY = $credential.Password
        $secureKey.Dispose()
        $credential = $null
    }
    $qwenKeyFile = Join-Path $projectRoot '.openclaw/secrets/dashscope.dpapi'
    if (Test-Path -LiteralPath $qwenKeyFile) {
        $secureKey = ConvertTo-SecureString -String ((Get-Content -LiteralPath $qwenKeyFile -Raw).Trim())
        $credential = [System.Net.NetworkCredential]::new('', $secureKey)
        $env:DASHSCOPE_API_KEY = $credential.Password
        $secureKey.Dispose()
        $credential = $null
    }
    [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
    $OutputEncoding = [System.Text.UTF8Encoding]::new($false)
    # Windows PowerShell 5.1 converts native stderr into ErrorRecords.
    # Allow diagnostic stderr and use the process exit code to detect failure.
    $ErrorActionPreference = 'Continue'
    if ($useGlobalCli) {
        & openclaw @args
    } else {
        & $nodeExe $entry @args
    }
    $commandExitCode = $LASTEXITCODE
    $ErrorActionPreference = 'Stop'
} finally {
    $env:Path = $previousPath
    $env:OPENCLAW_STATE_DIR = $previousState
    $env:OPENCLAW_CONFIG_PATH = $previousConfig
    $env:DEEPSEEK_API_KEY = $previousKey
    $env:DASHSCOPE_API_KEY = $previousQwenKey
    [Console]::OutputEncoding = $previousConsoleEncoding
    $OutputEncoding = $previousPipelineEncoding
}
exit $commandExitCode
