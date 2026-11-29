# Summarize fictional local messages with the upstream read-only MCP.
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$python = Join-Path $projectRoot '.venv/Scripts/python.exe'
& $python (Join-Path $projectRoot 'tests/mail_helpers.py')
if ($LASTEXITCODE -ne 0) { throw 'Local mail fixture setup failed.' }
$before = & $python (Join-Path $projectRoot 'tests/mail_snapshot.py')
if ($LASTEXITCODE -ne 0) { throw 'Mailbox snapshot failed.' }
$prompt = '请总结 Brahms 邮箱中主题包含 MUSIC-APPRECIATION 的邮件，列出每封邮件的要点。'
$raw = & (Join-Path $PSScriptRoot 'openclaw.ps1') agent exec --cwd (Join-Path $projectRoot '.openclaw/workspace') --state-dir (Join-Path $projectRoot '.openclaw') --model deepseek/deepseek-flash --config (Join-Path $projectRoot '.openclaw/openclaw.json') --thinking off --code-mode direct --timeout 180 --json $prompt 2> (Join-Path $projectRoot 'logs/openclaw-email-summary.stderr.log')
$code = $LASTEXITCODE
$raw | Set-Content -LiteralPath (Join-Path $projectRoot 'docs/openclaw-email-summary.json') -Encoding utf8
$after = & $python (Join-Path $projectRoot 'tests/mail_snapshot.py')
if ($LASTEXITCODE -ne 0) { throw 'Final mailbox snapshot failed.' }
$result = ($raw -join "`n") | ConvertFrom-Json
$tools = @($result.toolSummary.tools)
$readCalled = $tools -contains 'email_reader__get_emails_content'
$listCalled = $tools -contains 'email_reader__list_emails_metadata'
$unchanged = ($before -join "`n") -eq ($after -join "`n")
$factsPresent = $result.final.Contains('B204') -and $result.final.Contains('15:00') -and $result.final.Contains('11:59') -and $result.final.Contains('2027')
$passed = $code -eq 0 -and $result.ok -and $readCalled -and $listCalled -and $unchanged -and $factsPresent
[ordered]@{status=$(if($passed){'PASS'}else{'FAIL'});exit_code=$code;model=$result.model;provider=$result.provider;metadata_tool_called=$listCalled;content_tool_called=$readCalled;mailbox_uids_and_flags_unchanged=$unchanged;summary_contains_fixture_facts=$factsPresent;prompt=$prompt;tools=$tools;before=($before|ConvertFrom-Json);after=($after|ConvertFrom-Json);checked_at=(Get-Date -Format o)} | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath (Join-Path $projectRoot 'docs/email-summary-verification.json') -Encoding utf8
if (-not $passed) { Write-Output 'FAIL: inspect docs/email-summary-verification.json and logs/openclaw-email-summary.stderr.log.'; exit 1 }
Write-Output 'PASS: OpenClaw + DeepSeek summarized the local test emails through the upstream MCP; mailbox state unchanged.'
Write-Output $result.final
