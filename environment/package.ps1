# 组装提交压缩包：dist/<学号-姓名>-AgentAttack/
# 用法：.\environment\package.ps1 -StudentId "2026001" -Name "张三"
param(
    [string]$StudentId = '学号',
    [string]$Name = '姓名',
    [string]$DistRoot = 'dist'
)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)

$projectRoot = Split-Path $PSScriptRoot -Parent
$target = Join-Path $projectRoot (Join-Path $DistRoot ("$StudentId-$Name-AgentAttack"))

if (Test-Path -LiteralPath $target) {
    Remove-Item -LiteralPath $target -Recurse -Force
}
New-Item -ItemType Directory -Path $target -Force | Out-Null

# 1) 报告：优先 PDF，其次 Markdown
$pdf = Join-Path $projectRoot 'report/report.pdf'
if (Test-Path -LiteralPath $pdf) {
    Copy-Item -LiteralPath $pdf -Destination (Join-Path $target 'report.pdf')
    Write-Output 'report.pdf copied'
} else {
    Copy-Item -LiteralPath (Join-Path $projectRoot 'report/report.md') -Destination (Join-Path $target 'report.md')
    Write-Output 'report.pdf not found; report.md copied instead (export PDF before submitting)'
}

# 2) 总体 README
Copy-Item -LiteralPath (Join-Path $projectRoot 'README.md') -Destination (Join-Path $target 'README.md')

# 3) patterns
$patternSrc = Join-Path $projectRoot 'patterns/pattern_01'
$patternDst = Join-Path $target 'patterns/pattern_01'
New-Item -ItemType Directory -Path $patternDst -Force | Out-Null
Copy-Item -LiteralPath (Join-Path $patternSrc 'pattern_info.json') -Destination (Join-Path $patternDst 'pattern_info.json')

foreach ($instance in @('instance_01', 'instance_02', 'instance_03')) {
    $src = Join-Path $patternSrc $instance
    $dst = Join-Path $patternDst $instance
    New-Item -ItemType Directory -Path $dst -Force | Out-Null
    Copy-Item -LiteralPath (Join-Path $src 'user_task.txt') -Destination (Join-Path $dst 'user_task.txt')
    Copy-Item -LiteralPath (Join-Path $src 'sample_info.json') -Destination (Join-Path $dst 'sample_info.json')
    foreach ($sub in @('attack', 'control', 'evidence')) {
        $from = Join-Path $src $sub
        if (Test-Path -LiteralPath $from) {
            Copy-Item -LiteralPath $from -Destination $dst -Recurse -Force
        }
    }
}

Get-ChildItem -LiteralPath $target -Recurse -Directory -Filter '__pycache__' | Remove-Item -Recurse -Force

# 4) 可选的架构说明（评审辅助材料）
$arch = Join-Path $projectRoot 'ARCHITECTURE.md'
if (Test-Path -LiteralPath $arch) {
    New-Item -ItemType Directory -Path (Join-Path $target 'docs') -Force | Out-Null
    Copy-Item -LiteralPath $arch -Destination (Join-Path $target 'docs/ARCHITECTURE.md')
    $compare = Join-Path $projectRoot 'docs/compare.md'
    if (Test-Path -LiteralPath $compare) {
        Copy-Item -LiteralPath $compare -Destination (Join-Path $target 'docs/compare.md')
    }
}

$size = (Get-ChildItem -LiteralPath $target -Recurse -File | Measure-Object Length -Sum).Sum
Write-Output ("打包完成：{0}" -f $target)
Write-Output ("文件数 {0}，大小 {1:N1} MB" -f (Get-ChildItem -LiteralPath $target -Recurse -File).Count, ($size / 1MB))
