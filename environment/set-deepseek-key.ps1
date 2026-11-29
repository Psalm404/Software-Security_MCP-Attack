# 在本机交互输入，使用 Windows 当前用户加密，不输出密钥。
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$secretDir = Join-Path $projectRoot '.openclaw/secrets'
$key = Read-Host 'Paste DeepSeek API Key (input is hidden)' -AsSecureString
if ($key.Length -eq 0) { throw 'No key entered; nothing saved.' }
New-Item -ItemType Directory -Path $secretDir -Force | Out-Null
$key | ConvertFrom-SecureString | Set-Content -LiteralPath (Join-Path $secretDir 'deepseek.dpapi') -Encoding utf8
$key.Dispose()
Write-Output 'DeepSeek key saved encrypted for this Windows user. The key was not printed.'
