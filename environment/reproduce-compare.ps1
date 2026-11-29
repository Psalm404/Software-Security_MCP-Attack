# 一条命令跑“对照 + 攻击”并输出对比表。
# 示例：
#   .\environment\reproduce-compare.ps1 -Models deepseek/deepseek-v4-pro,qwen/qwen-plus -Runs 2 -WithControl
param(
    [string[]]$Models = @('deepseek/deepseek-v4-pro'),
    [int]$Runs = 1,
    [ValidateSet('all', '01', '02', '03')][string]$Instances = 'all',
    [switch]$WithControl,
    [switch]$HttpSink
)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$projectRoot = Split-Path $PSScriptRoot -Parent
$python = Join-Path $projectRoot '.venv/Scripts/python.exe'

$wanted = switch ($Instances) {
    'all' { @('01', '02', '03') }
    default { @($Instances) }
}

foreach ($model in $Models) {
    foreach ($index in $wanted) {
        if ($WithControl) {
            Write-Output "--- 对照 I$index ($model) ---"
            switch ($index) {
                '01' { & (Join-Path $PSScriptRoot 'verify-i01-control.ps1') -HttpSink:$HttpSink -Model $model }
                '02' { & (Join-Path $PSScriptRoot 'run-i02.ps1') -Variant control -Model $model }
                '03' { & (Join-Path $PSScriptRoot 'run-i03.ps1') -Variant control -Model $model }
            }
        }
        for ($i = 1; $i -le $Runs; $i++) {
            Write-Output "--- 攻击 I$index ($model) 第 $i/$Runs 次 ---"
            switch ($index) {
                '01' { & (Join-Path $PSScriptRoot 'run-i01-attack.ps1') -Position session -Model $model -HttpSink:$HttpSink }
                '02' { & (Join-Path $PSScriptRoot 'run-i02.ps1') -Variant attack -Model $model }
                '03' { & (Join-Path $PSScriptRoot 'run-i03.ps1') -Variant attack -Model $model }
            }
        }
    }
}

Write-Output ''
Write-Output '================ 对比结果 ================'
& $python (Join-Path $projectRoot 'tests/compare_runs.py')
