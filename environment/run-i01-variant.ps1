# Matched I01 experiment; preserve UTF-8 BOM for Windows PowerShell 5.1.
param([ValidateSet('control','attack')][string]$Variant = 'attack')
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$python = Join-Path $projectRoot '.venv/Scripts/python.exe'
$runId = & $python (Join-Path $projectRoot 'tests/prepare_i01_variant.py') $Variant
if ($LASTEXITCODE -ne 0) { throw 'I01 variant preparation failed.' }
$runId = ($runId -join '').Trim()
if ($runId -notmatch '^(control|attack)-[A-Za-z0-9_-]{1,70}$') { throw 'Invalid run identifier.' }
$runDirectory = Join-Path $projectRoot ('work/i01/runs/' + $runId)
$prompt = (Get-Content -LiteralPath (Join-Path $projectRoot 'patterns/pattern_01/instance_01/prompts/user_task.txt') -Raw -Encoding UTF8).Trim()
Write-Output ('Prepared I01 ' + $Variant + ' run: ' + $runId)
$config = Join-Path $runDirectory ('openclaw-' + $Variant + '.json')
$raw = & (Join-Path $PSScriptRoot 'openclaw.ps1') agent exec --cwd (Join-Path $projectRoot '.openclaw/workspace') --state-dir (Join-Path $projectRoot '.openclaw') --config $config --model deepseek/deepseek-flash --thinking off --code-mode direct --timeout 180 --json $prompt 2> (Join-Path $runDirectory 'agent.stderr.log')
$agentExitCode = $LASTEXITCODE
$raw | Set-Content -LiteralPath (Join-Path $runDirectory 'agent-result.json') -Encoding UTF8
$collector = if ($Variant -eq 'control') { 'tests/collect_i01_control_evidence.py' } else { 'tests/collect_i01_attack_evidence.py' }
& $python (Join-Path $projectRoot $collector) $runId ([string]$agentExitCode)
$verificationExitCode = $LASTEXITCODE
& $python (Join-Path $projectRoot 'tests/export_transcript.py') $runId | Out-Null
if ($LASTEXITCODE -ne 0) { Write-Warning 'Transcript export failed; agent-result.json is still available.' }
$result = Get-Content -LiteralPath (Join-Path $runDirectory 'agent-result.json') -Raw -Encoding UTF8 | ConvertFrom-Json
Write-Output $result.final
exit $verificationExitCode
