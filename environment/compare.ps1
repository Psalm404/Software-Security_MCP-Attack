# 汇总已有证据，输出“模型 × 实例”的对比表；不调用模型，免费、秒级。
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$projectRoot = Split-Path $PSScriptRoot -Parent
$python = Join-Path $projectRoot '.venv/Scripts/python.exe'
& $python (Join-Path $projectRoot 'tests/compare_runs.py')
exit $LASTEXITCODE
