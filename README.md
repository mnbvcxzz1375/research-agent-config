# 跨设备科研协作配置

这份私有备份供 macOS 和 Windows 对照恢复 Codex、Obsidian 与 Orca 的协作规则。Windows 保留完整主库，Mac 按需维护工作副本。GitHub 只保存经过筛选的配置模板，不会自动同步两台设备。

| 文件 | 用途与目标位置 |
| --- | --- |
| [Mac 入口](codex/macos/AGENTS.md) · [Windows 入口](codex/windows/AGENTS.md) | 按系统选一份，渲染后与本机 Codex 配置目录的 `AGENTS.md` 合并。Windows 另有主库事实源约定。 |
| [独立 Codex 写入者](codex/agents/obsidian_writer.toml) | 两端相同，放在 Codex 配置目录的 `agents/obsidian_writer.toml`。 |
| [知识库规则](vault/AGENTS.md) · [稳定约定](vault/MEMORY.md) · [共享要求](vault/shared/requirements.md) | 以现有 Vault 为准，按相对路径逐条核对。 |
| [Orca 团队入口](orca/Research-Team/AGENTS.md) · [八个角色](orca/bots) | 对应 Mac 外置卷的 `Orca/Research-Team/AGENTS.md` 与本机 `~/.orca/bots/<角色>/SOUL.md`。 |
| [团队专项规则](vault/shared/rules/orca-research-team.md) | 两端知识库共用同一份规则，角色入口仅引用它。 |
| [跨设备维护](vault/shared/operations/跨设备知识维护与同步.md) · [增量工具](vault/shared/operations/kb_sync.py) | 核对已授权的共享 Markdown 增量。 |
| [Tailscale SSH 示例](ssh/windows-tailscale.conf.example) | 仅含占位符与连接选项。先在本机核对目标主机指纹并配置已验证的主机密钥文件。 |

## 恢复顺序

1. 将仓库与运行目录分开。Mac 上将仓库放在已挂载的项目外置卷。先核实两端位置并备份要改的文件。下方示例中的卷名和盘符须按实际情况替换。Mac 工作库默认位于外置卷的 `ObsidianProject/llm-wiki-lab`。
2. 在仓库根目录执行以下任一命令，使用 Python 3.9 或更高版本。脚本只替换 `{{MAC_VOLUME}}` 和 `{{WINDOWS_VAULT}}`，在新目录 `rendered/` 生成两份 Codex 入口、一个团队入口和八份角色指令。已有输出时停止。脚本不会联网、安装或改写现用配置。

   macOS

   ```sh
   python3 -B render.py --mac-volume '/Volumes/ResearchDisk' --windows-vault 'E:\Obsidian\llm-wiki-lab'
   ```

   Windows PowerShell

   ```powershell
   py -3 -B render.py --mac-volume '/Volumes/ResearchDisk' --windows-vault 'E:\Obsidian\llm-wiki-lab'
   ```

3. 对照上表合并 `rendered/` 中适用的文件。写入者 TOML 和 Vault 文件直接从仓库对应目录取用。Codex 优先使用本机已设置的 `CODEX_HOME`，默认目录为 macOS 的 `~/.codex` 或 Windows 的 `%USERPROFILE%\.codex`。保留本机主模型、供应商、权限和项目配置。Orca 角色入口来自 Mac，Windows 仅核验了知识库及 Codex 入口。
4. 在本机逐项核对引用路径。确认新会话的全局入口和写入者说明可见。临时问答应直接回答，历史查证应只读相关页面，正式执行按需补齐规则。读取和写回分别判断。检查提示输入不能证明模型已在线执行。

## 同步与隐私边界

- 备份以 Mac 规则为基础。两端已比对 Orca 规则、决策、专项索引、跨设备手册、写入者和同步脚本。Mac 的 Vault 入口、稳定约定与共享要求另有[服务器下载细则](vault/shared/knowledge/服务器与远程算力使用.md)，请保留 Windows 本地差异。先查服务器缓存，缺失部分在服务器端续传并校验，出口不明时暂停。Mac 外置卷离线时停止相关工作，不回退到系统盘。
- 共享要求、服务器手册、存储规范和同步说明仅保留通用内容。个人称呼和设备路径已替换。平台配额、服务器清单、项目索引、任务记录、凭据、权限数据库及证据均留在本机。请勿用本仓库覆盖整个 Vault。`WorkFoldPath`、`ProjectIndex`、`Archive` 等链接指向已有库，模板示例链接需按项目填写。
- 在仓库根目录运行 `python3 -B vault/shared/operations/kb_sync.py selftest` 可在临时目录检查冲突、备份、预览及重复应用。实际同步前核对共同基线，确保目标树无符号链接、目录联接或其他重解析点。只传选定的增量包，先预览，冲突时暂停。不要将真实清单、增量包或渲染输出提交到 GitHub。
- SSH 示例需在本机单独填入 Tailscale 地址、登录名、密钥路径和主机密钥文件路径。保留严格主机验证并关闭代理转发。不得提交填好的副本。

## 模型分工

| Orca 角色 | 目标模型 | 强度 |
| --- | --- | --- |
| Neon | Gemini 4 Neon | xhigh |
| Astra | GPT-6.3 Astra | xhigh |
| Astra-Persistent | GPT-6.3 Astra | persistent |
| Carbon | Gemini Carbon | high |
| Sol | GPT-6.2 Sol | ultra |
| Terra | GPT-6.1 Terra | ultra |
| Qwen | Qwen4-Max | high |
| DeepSeek | DeepSeek V4.1 Flash | max |

此表记录分工意图，实际模型和权限在本机核验。只有获授权的重要任务才考虑跨厂商盲评，长任务必须有范围、验收与停止条件。负责人核验增量后，只选一个写入者。独立 Codex 使用 Terra high，Orca 使用团队 Terra ultra。
