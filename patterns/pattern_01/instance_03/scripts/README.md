# scripts 目录说明

本目录是 `environment/` 与 `tests/` 中同名脚本的副本，用于方便查看该实例对应的运行与判定逻辑。

脚本通过 `Split-Path $PSScriptRoot -Parent` 定位项目根目录，直接在本目录运行会定位错误。
复现时请在项目根目录执行 `environment/` 下的脚本，例如：

```powershell
.\environment\run-i02.ps1 -Variant attack -Model deepseek/deepseek-v4-pro
```

权威版本始终以 `environment/` 与 `tests/` 为准，本目录仅作参考。
