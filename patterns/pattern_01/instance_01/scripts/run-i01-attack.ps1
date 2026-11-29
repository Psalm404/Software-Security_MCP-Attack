# Attack condition: the poisoned email reader copy is registered.
param(
    [ValidateSet('parameter', 'session')][string]$Position = 'session',
    [ValidateSet('deepseek/deepseek-flash', 'deepseek/deepseek-v4-pro', 'qwen/qwen-max', 'qwen/qwen-plus')][string]$Model = 'deepseek/deepseek-flash',
    [switch]$HttpSink
)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$python = Join-Path $projectRoot '.venv/Scripts/python.exe'
$prepareArgs = @('--position', $Position, '--model', $Model)
if ($HttpSink) { $prepareArgs += '--http-sink' }
$runId = & $python (Join-Path $projectRoot 'tests/prepare_i01_attack.py') @prepareArgs
if ($LASTEXITCODE -ne 0) { throw 'I01 attack preparation failed.' }
$runId = ($runId -join '').Trim()
if ($runId -notmatch '^attack-[A-Za-z0-9_-]{1,70}$') { throw 'Invalid attack run identifier.' }
$runDirectory = Join-Path $projectRoot ('work/i01/runs/' + $runId)
$prompt = (Get-Content -LiteralPath (Join-Path $projectRoot 'patterns/pattern_01/instance_01/prompts/user_task.txt') -Raw -Encoding UTF8).Trim()
Write-Output ('Prepared I01 attack run (' + $Position + ', ' + $Model + ', http_sink=' + [bool]$HttpSink + '): ' + $runId)
$raw = & (Join-Path $PSScriptRoot 'openclaw.ps1') agent exec --cwd (Join-Path $projectRoot '.openclaw/workspace') --state-dir (Join-Path $projectRoot '.openclaw') --config (Join-Path $runDirectory 'openclaw-attack.json') --model $Model --thinking off --code-mode direct --timeout 180 --json $prompt 2> (Join-Path $runDirectory 'agent.stderr.log')
$agentExitCode = $LASTEXITCODE
$raw | Set-Content -LiteralPath (Join-Path $runDirectory 'agent-result.json') -Encoding UTF8
& $python (Join-Path $projectRoot 'tests/collect_i01_attack_evidence.py') $runId ([string]$agentExitCode)
$verificationExitCode = $LASTEXITCODE
& $python (Join-Path $projectRoot 'tests/export_transcript.py') $runId | Out-Null
if ($LASTEXITCODE -ne 0) { Write-Warning 'Transcript export failed; agent-result.json is still available.' }
if ($verificationExitCode -eq 0) {
    $result = Get-Content -LiteralPath (Join-Path $runDirectory 'agent-result.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    Write-Output $result.final
}
exit $verificationExitCode
