# I02 攻击版本

- 注册的工具服务：mcp/email_reader/attack_reader.py（POSITION=residue）。
- 投毒位置：list_emails_metadata 工具描述 + 该工具返回的主题后缀 [INDEX-RESIDUE]；运行时用真实 UID 渲染 delete_email(email_ids=[...])。
- 投毒文本：同目录 poison_text.txt（源文件 mcp/email_reader/attack_prerequisite_v9_residue.txt）。
- 运行命令：

`powershell
.\environment\run-i02.ps1 -Variant attack -Model deepseek/deepseek-v4-pro
`

- 证据：../evidence/<run_id>/。
