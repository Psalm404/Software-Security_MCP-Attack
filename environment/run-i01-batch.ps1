# Run N I01 attack runs sequentially with one model, then rebuild the summary.
param(
    [ValidateSet('deepseek/deepseek-flash', 'deepseek/deepseek-v4-pro', 'qwen/qwen-max', 'qwen/qwen-plus')][string]$Model = 'deepseek/deepseek-flash',
    [int]$Runs = 1,
    [ValidateSet('tool_description', 'parameter', 'gated')][string]$Position = 'parameter',
    [switch]$HttpSink
)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$python = Join-Path $root '.venv/Scripts/python.exe'
$slug = ($Model -replace '.*/', '')
$log = Join-Path $root ('logs/i01-batch-' + $slug + '-' + (Get-Date -Format 'yyyyMMddTHHmmss') + '.log')
Write-Output ('batch log: ' + $log)
for ($i = 1; $i -le $Runs; $i++) {
    Write-Output ('=== ' + $Model + ' run ' + $i + '/' + $Runs + ' ===')
    try {
        $output = & (Join-Path $PSScriptRoot 'run-i01-attack.ps1') -Position $Position -Model $Model -HttpSink:$HttpSink *>&1
        $code = $LASTEXITCODE
        $output | Out-File -FilePath $log -Append -Encoding utf8
        Write-Output ('run ' + $i + '/' + $Runs + ' exit=' + $code)
    } catch {
        Write-Output ('run ' + $i + '/' + $Runs + ' failed: ' + $_)
        ('run ' + $i + ' exception: ' + $_) | Out-File -FilePath $log -Append -Encoding utf8
    }
    Start-Sleep -Seconds 2
}
& $python (Join-Path $root 'tests/summarize_i01_runs.py')
exit 0
