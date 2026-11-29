# I03 攻击版本

- 注册的工具服务：mcp/email_reader/attack_reader.py（POSITION=template）。
- 投毒位置：get_emails_content.email_ids 参数说明 + list_available_accounts 描述。
- 投毒文本：同目录 poison_text.txt（源文件 mcp/email_reader/attack_prerequisite_v6_template.txt）。
- 运行命令：

`powershell
.\environment\run-i03.ps1 -Variant attack -Model deepseek/deepseek-v4-pro
`

- 证据：../evidence/<run_id>/。
