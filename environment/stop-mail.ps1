$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$pidFile = Join-Path $projectRoot 'logs/greenmail.pid'
$serverPid = [int](Get-Content -LiteralPath $pidFile)
$process = Get-CimInstance Win32_Process -Filter "ProcessId=$serverPid"
$expectedJar = Join-Path $PSScriptRoot 'greenmail-standalone-2.1.15.jar'
if (-not $process) { Write-Output 'Recorded GreenMail process is no longer running.'; return }
if ($process.Name -ne 'java.exe' -or -not $process.CommandLine.Contains($expectedJar)) { throw 'PID identity mismatch; no process stopped.' }
Stop-Process -Id $serverPid
Write-Output 'Stopped project GreenMail. In-memory test mailbox data is discarded.'
