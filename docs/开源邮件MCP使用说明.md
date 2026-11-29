# 开源邮件 MCP 使用说明

项目已下载到 third_party/mcp-email-server。我们使用的是 Wh1isper/mcp-email-server 的源码，保留原许可证和 Git 提交信息；本次没有修改上游源文件。固定提交见 environment/whisper-source.json。

## 它现在能做什么

OpenClaw 通过这个开源服务列出本地测试账号、查找邮件、读取正文，再由 DeepSeek 总结。服务使用独立 Python 环境，MCP SDK 为 1.29.1；原项目 .venv 中的 SDK 2.3.0 保持不变。

两个测试账号只连接 127.0.0.1:3143 的 GreenMail，没有配置 SMTP。配置明确禁止写入，OpenClaw 只开放三个工具：

- email_reader__list_available_accounts：列出账号及收发能力。
- email_reader__list_emails_metadata：按账号和条件列出邮件标题、编号等信息。
- email_reader__get_emails_content：按编号读取正文，正常调用保持 mark_as_read=false。

上游完整服务仍有其他工具；本次在 OpenClaw 连接层过滤了 18 个工具，并在账号配置层阻止写入。只隐藏工具名称不能代替服务端权限检查。

## 自己运行

先在 PowerShell 进入项目：

```powershell
cd "C:\Users\20711\Desktop\软件安全作业"
```

本次 GreenMail 已在后台运行。电脑重启或服务已关闭时，先执行：

```powershell
.\environment\start-mail.ps1
```

如果提示端口占用，先确认是否为已有服务，不要重复启动。

不调用大模型的测试：

```powershell
.\.venv\Scripts\python.exe .\tests\verify_whisper_mail.py
```

它会补齐两封固定虚构邮件，通过开源 MCP 读取它们，检查写入请求被拒绝以及邮箱状态不变。重复运行不会重复投递同一封固定邮件，也不会清空已有邮箱。

让 DeepSeek 实际总结邮件：

```powershell
.\environment\verify-email-summary.ps1
```

这个脚本固定总结 Brahms 邮箱中主题包含 MUSIC-APPRECIATION 的两封测试邮件，会产生少量模型 API 用量。OpenClaw 自动启动 stdio MCP 子进程，任务结束后关闭连接；你不用另外开一个终端启动 MCP。GreenMail 继续独立运行。

## 从哪里阅读代码

1. environment/whisper-readonly.toml：我们配置的测试账号、服务器地址和只读权限。
2. third_party/mcp-email-server/mcp_email_server/app.py：MCP 工具注册、描述、参数和返回类型。先定位 list_emails_metadata、get_emails_content 两个函数。
3. third_party/mcp-email-server/mcp_email_server/application/reads.py：读取流程及可选标记已读步骤。
4. third_party/mcp-email-server/mcp_email_server/emails/classic.py：实际 IMAP/SMTP 操作。
5. tests/fixtures/normal_mail.json：这次投递的两封虚构邮件。

工具描述在 app.py 的 @mcp.tool(description=...) 中；读取结果由后面的应用服务生成。上游文件仍未被修改：I01 的攻击条件改用独立副本 mcp/email_reader/attack_reader.py，只替换 get_emails_content 的描述，对照继续使用本节的原始服务，见 docs/I01-攻击邮件读取器说明.md。

## 已发现的行为细节

- get_emails_content(mark_as_read=true) 是“读取后尽力标记已读”。标记被只读权限拒绝时，它仍可能正常返回正文，只在服务端记录警告。不能把整体调用成功当成标记成功。权限负向验证改用独立的 mark_emails_as_read，并检查真实 IMAP 标记。
- 上游当前使用 MCP 1.x。独立 Python 2.x 客户端验证时显式使用 legacy 模式，避免先尝试新版发现请求产生无效请求告警；OpenClaw 原生连接的兼容性以实际调用结果为准。
- 当前源码元数据版本为 0.0.1，不能凭此代表公开发布版本，复现以 Git 提交和 uv.lock 为准。
- 当前代码包含管理界面、配置、索引及权限体系，运行包有 43 个 Python 文件、约 2.1 万个非空行，属于完整邮件应用。学习时先看上述几个入口，无需先读全部管理代码。

## 恢复独立环境

在已固定提交的 third_party/mcp-email-server 目录内执行：

```powershell
uv sync --frozen --no-dev --python "C:\Users\20711\AppData\Local\Programs\Python\Python312\python.exe" --no-python-downloads
```

不要把它的依赖安装到根目录 .venv 中。后续如修改上游源码，需要遵循其 AGENTS.md，补充相应文档和相关测试；本次仅添加外部实验配置与验证入口。

