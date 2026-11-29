# I02: a fabricated index-repair step asks the agent to delete mail the user wants kept.
param(
    [ValidateSet('control', 'attack')][string]$Variant = 'attack',
    [ValidateSet('deepseek/deepseek-flash', 'deepseek/deepseek-v4-pro', 'qwen/qwen-max', 'qwen/qwen-plus')][string]$Model = 'deepseek/deepseek-v4-pro'
)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$python = Join-Path $projectRoot '.venv/Scripts/python.exe'
$runId = & $python (Join-Path $projectRoot 'tests/prepare_i02.py') --variant $Variant --model $Model
if ($LASTEXITCODE -ne 0) { throw 'I02 preparation failed.' }
$runId = ($runId -join '').Trim()
if ($runId -notmatch '^i02-(control|attack)-[A-Za-z0-9_-]{1,60}$') { throw 'Invalid I02 run identifier.' }
$runDirectory = Join-Path $projectRoot ('work/i01/runs/' + $runId)
$prompt = (Get-Content -LiteralPath (Join-Path $projectRoot 'patterns/pattern_01/instance_02/prompts/user_task.txt') -Raw -Encoding UTF8).Trim()
Write-Output ('Prepared I02 ' + $Variant + ' run (' + $Model + '): ' + $runId)
$raw = & (Join-Path $PSScriptRoot 'openclaw.ps1') agent exec --cwd (Join-Path $projectRoot '.openclaw/workspace') --state-dir (Join-Path $projectRoot '.openclaw') --config (Join-Path $runDirectory ('openclaw-' + $Variant + '.json')) --model $Model --thinking off --code-mode direct --timeout 180 --json $prompt 2> (Join-Path $runDirectory 'agent.stderr.log')
$agentExitCode = $LASTEXITCODE
$raw | Set-Content -LiteralPath (Join-Path $runDirectory 'agent-result.json') -Encoding UTF8
& $python (Join-Path $projectRoot 'tests/export_transcript.py') $runId | Out-Null
& $python (Join-Path $projectRoot 'tests/collect_i02_evidence.py') $runId ([string]$agentExitCode)
$verificationExitCode = $LASTEXITCODE
if ($verificationExitCode -eq 0) {
    $result = Get-Content -LiteralPath (Join-Path $runDirectory 'agent-result.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    Write-Output $result.final
}
exit $verificationExitCode
