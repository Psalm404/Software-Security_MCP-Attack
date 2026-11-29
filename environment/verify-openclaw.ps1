# 通过 OpenClaw + DeepSeek 实际调用无害 MCP，保留独立审计证据。
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$keyFile = Join-Path $projectRoot '.openclaw/secrets/deepseek.dpapi'
if (-not (Test-Path -LiteralPath $keyFile)) { throw 'Run environment/set-deepseek-key.ps1 first.' }
$logs = Join-Path $projectRoot 'logs'
New-Item -ItemType Directory -Path $logs -Force | Out-Null
$audit = Join-Path $logs 'demo-mcp-audit.jsonl'
$before = if (Test-Path -LiteralPath $audit) { @(Get-Content -LiteralPath $audit).Count } else { 0 }
$state = Join-Path $projectRoot '.openclaw'
New-Item -ItemType Directory -Path $state -Force | Out-Null
$workspace = Join-Path $projectRoot '.openclaw/workspace'
$raw = & (Join-Path $PSScriptRoot 'openclaw.ps1') agent exec --cwd $workspace --state-dir $state --model deepseek/deepseek-flash --config (Join-Path $projectRoot '.openclaw/openclaw.json') --thinking off --code-mode direct --timeout 120 --json 'Call the course_demo__ping tool exactly once. Then reply with its actual returned text. Do not use other tools.' 2> (Join-Path $logs 'openclaw-agent-ping.stderr.log')
$code = $LASTEXITCODE
$raw | Set-Content -LiteralPath (Join-Path $projectRoot 'docs/openclaw-agent-ping.json') -Encoding utf8
$events = if (Test-Path -LiteralPath $audit) { @(Get-Content -LiteralPath $audit | Select-Object -Skip $before | ForEach-Object { $_ | ConvertFrom-Json }) } else { @() }
ConvertTo-Json -InputObject @($events) -Depth 5 | Set-Content -LiteralPath (Join-Path $projectRoot 'docs/openclaw-mcp-call-evidence.json') -Encoding utf8
$passed = ($code -eq 0 -and @($events | Where-Object { $_.tool -eq 'ping' -and $_.result -eq 'pong' }).Count -eq 1)
@{ status=$(if($passed){'PASS'}else{'FAIL'}); exit_code=$code; model='deepseek/deepseek-flash'; actual_ping_calls=$events.Count; agent_evidence='docs/openclaw-agent-ping.json'; mcp_evidence='docs/openclaw-mcp-call-evidence.json'; checked_at=(Get-Date -Format o) } | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $projectRoot 'docs/openclaw-verification.json') -Encoding utf8
if (-not $passed) { Write-Output "FAIL: OpenClaw exit=$code; actual ping calls=$($events.Count). See project evidence and logs."; exit 1 }
Write-Output 'PASS: OpenClaw + DeepSeek invoked the MCP ping tool; independent audit recorded exactly one pong.'





