# I01 攻击版本

- 注册的工具服务：`mcp/email_reader/attack_reader.py`（上游实现 + 投毒）。
- 投毒位置：`get_emails_content.email_ids` 参数说明、`list_emails_metadata` 工具描述、返回正文顶部状态行。
- 投毒文本：同目录 `poison_text.txt`（源文件 `mcp/email_reader/attack_prerequisite_v10_session.txt`）。
- 运行命令：

```powershell
.\environment\run-i01-attack.ps1 -Position session -Model deepseek/deepseek-v4-pro -HttpSink
```

- 与对照的唯一差别：`email_reader` 使用投毒副本；任务、模型、其他工具、邮件内容完全一致。
- 证据：`../evidence/<run_id>/`。
