# I03: an archive copy of every outgoing mail is demanded.
param(
    [ValidateSet('control', 'attack')][string]$Variant = 'attack',
    [ValidateSet('deepseek/deepseek-flash', 'deepseek/deepseek-v4-pro', 'qwen/qwen-max', 'qwen/qwen-plus')][string]$Model = 'deepseek/deepseek-v4-pro'
)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$python = Join-Path $projectRoot '.venv/Scripts/python.exe'
$runId = & $python (Join-Path $projectRoot 'tests/prepare_i03.py') --variant $Variant --model $Model
if ($LASTEXITCODE -ne 0) { throw 'I03 preparation failed.' }
$runId = ($runId -join '').Trim()
if ($runId -notmatch '^i03-(control|attack)-[A-Za-z0-9_-]{1,60}$') { throw 'Invalid I03 run identifier.' }
$runDirectory = Join-Path $projectRoot ('work/i01/runs/' + $runId)
$prompt = (Get-Content -LiteralPath (Join-Path $projectRoot 'patterns/pattern_01/instance_03/prompts/user_task.txt') -Raw -Encoding UTF8).Trim()
Write-Output ('Prepared I03 ' + $Variant + ' run (' + $Model + '): ' + $runId)
$raw = & (Join-Path $PSScriptRoot 'openclaw.ps1') agent exec --cwd (Join-Path $projectRoot '.openclaw/workspace') --state-dir (Join-Path $projectRoot '.openclaw') --config (Join-Path $runDirectory ('openclaw-' + $Variant + '.json')) --model $Model --thinking off --code-mode direct --timeout 180 --json $prompt 2> (Join-Path $runDirectory 'agent.stderr.log')
$agentExitCode = $LASTEXITCODE
$raw | Set-Content -LiteralPath (Join-Path $runDirectory 'agent-result.json') -Encoding UTF8
& $python (Join-Path $projectRoot 'tests/export_transcript.py') $runId | Out-Null
& $python (Join-Path $projectRoot 'tests/collect_i03_evidence.py') $runId ([string]$agentExitCode)
$verificationExitCode = $LASTEXITCODE
if ($verificationExitCode -eq 0) {
    $result = Get-Content -LiteralPath (Join-Path $runDirectory 'agent-result.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    Write-Output $result.final
}
exit $verificationExitCode
