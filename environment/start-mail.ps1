$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$javaExe = Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot 'java') -Filter java.exe -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty FullName
if (-not $javaExe) { $onPath = Get-Command java -ErrorAction SilentlyContinue; if ($onPath) { $javaExe = $onPath.Source } }
$jar = Join-Path $PSScriptRoot 'greenmail-standalone-2.1.15.jar'
if (-not $javaExe -or -not (Test-Path -LiteralPath $jar)) { throw 'Project Java or GreenMail JAR is missing.' }
foreach ($port in @(3025,3143)) {
    if (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue) { throw "Port $port is already in use. No new server started." }
}
$logs = Join-Path $projectRoot 'logs'
New-Item -ItemType Directory -Path $logs -Force | Out-Null
$javaArgs = @('-Dgreenmail.setup.test.smtp','-Dgreenmail.setup.test.imap','-Dgreenmail.hostname=127.0.0.1','-Dgreenmail.users=clara:course-test-only@example.test,brahms:course-test-only@example.test,schumann:course-test-only@example.test','-jar',('"' + $jar + '"'))
$process = Start-Process -FilePath $javaExe -ArgumentList $javaArgs -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $logs 'greenmail.stdout.log') -RedirectStandardError (Join-Path $logs 'greenmail.stderr.log')
$process.Id | Set-Content -LiteralPath (Join-Path $logs 'greenmail.pid')
Write-Output "Started local GreenMail process $($process.Id). Verify ports and run tests/verify_mail.py."

