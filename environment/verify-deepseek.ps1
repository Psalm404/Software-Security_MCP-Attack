# 使用固定无害任务验证 DeepSeek；不记录请求头或密钥。
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$keyFile = Join-Path $projectRoot '.openclaw/secrets/deepseek.dpapi'
$evidence = Join-Path $projectRoot 'docs/deepseek-direct-verification.json'
if (-not (Test-Path -LiteralPath $keyFile)) {
    Write-Output 'BLOCKED: run environment/set-deepseek-key.ps1 in your terminal first.'
    exit 2
}
try {
    $secureKey = ConvertTo-SecureString -String ((Get-Content -LiteralPath $keyFile -Raw).Trim())
    $credential = [System.Net.NetworkCredential]::new('', $secureKey)
    $headers = @{ Authorization = 'Bearer ' + $credential.Password }
    $secureKey.Dispose()
    $credential = $null
    $catalog = Invoke-RestMethod -Uri 'https://api.deepseek.com/models' -Headers $headers -TimeoutSec 45
    $ids = @($catalog.data | ForEach-Object { $_.id })
    $selected = @('deepseek-flash','deepseek-v4-flash','deepseek-chat','deepseek-v4-pro') | Where-Object { $_ -in $ids } | Select-Object -First 1
    if (-not $selected) { throw 'No supported text model found in catalog.' }
    $body = @{model=$selected; messages=@(@{role='user';content='Reply with CONNECTION_OK only.'}); max_tokens=32; stream=$false; thinking=@{type='disabled'}} | ConvertTo-Json -Depth 8 -Compress
    $reply = Invoke-RestMethod -Uri 'https://api.deepseek.com/chat/completions' -Method Post -Headers $headers -ContentType 'application/json' -Body $body -TimeoutSec 90
    $content = $reply.choices[0].message.content
    if ([string]::IsNullOrWhiteSpace($content)) { throw 'Empty model reply.' }
    $result = [ordered]@{ status='PASS'; provider='deepseek'; model=$selected; available_models=$ids; reply=$content; usage=$reply.usage; openclaw_test='not_run'; checked_at=(Get-Date -Format o) }
    $result | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $evidence -Encoding utf8
    Write-Output "PASS: DeepSeek direct response, model=$selected. Evidence saved in docs/deepseek-direct-verification.json."
} catch {
    $status = $null
    if ($_.Exception.Response) { $status = [int]$_.Exception.Response.StatusCode }
    @{status='FAIL';http_status=$status;error_category=$_.Exception.GetType().Name;openclaw_test='not_run'} | ConvertTo-Json | Set-Content -LiteralPath $evidence -Encoding utf8
    Write-Output "FAIL: DeepSeek verification. HTTP status=$status. No credentials logged."
    exit 1
} finally {
    $headers = $null
    $body = $null
}

