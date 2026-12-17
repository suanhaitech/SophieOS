# SophieOS | Guide | 实践讨论的本地保存与接续

讨论需要跨次继续时保留必要目标、依据、判断与未决项。本文说明本地运行记录与工具；长期专业认识仍由主题维护，原始附件在获准来源管理。

## 范围与位置

核对本人已表达的保存范围。允许当次讨论不自动授权永久复制原文、长期个人解释或公开分享。已明确要求保存进度时按范围执行，不重复询问。

本机记录位于 `.practice-state/<topic>/<discussion>/`，被 `.gitignore` 排除。它继承本机访问条件，是当前电脑的工作副本，不是加密存储、云端私有服务或备份。当前 Agent 能读写、位置与保存范围获准时使用；不能由忽略规则推断其他人无法访问。不适用时改用经核实的私有承载或当前会话，说明接续限制。

不由本工具复制附件原件或提取全文。只记录获准的最少摘要、来源定位与工作进度。可在对应目录准备 `draft.md` 后保存；草稿同样是私人工作材料。

## 记录内容

以简短 Markdown 表达实际进度，不强制字段或认识状态：当前对象、目的、操作者与主题；必要来源、已读和未读范围；本人实际决定、AI 解释与假设、分歧和开放问题；保存或修改长期认识的实际范围和结果；下次起点、未完成事项及可能促使改判的反馈。未说出的原因保持未知，暂停或无新结论如实保留。

运行记录不是案例；真实经历与研究问题确有长期价值才按主题案例规则另行组织。

## 工具用法

从仓库根目录调用 [practice-discussion.py](../scripts/practice-discussion.py)，仅需 Python 标准库。只有 `python3` 时替换命令。标识是当前实例的运行定位，不是统一认知编号。

```powershell
python scripts/practice-discussion.py list --topic public-account-writing
python scripts/practice-discussion.py read --topic public-account-writing --discussion writing-review
python scripts/practice-discussion.py save --topic public-account-writing --discussion writing-review --expect missing --body-file .practice-state/public-account-writing/writing-review/draft.md
```

更新先 `read` 并理解当前记录，再把返回的 `revision` 原值填入 `--expect`，将新的 Markdown 文件通过 `--body-file` 保存。指定历史版本可用 `read --revision <revision>` 读取归档，比较后按当前版本另存修订，不覆盖历史。

工具返回 JSON，Agent 用日常语言说明结果，不要求 Sophie 操作命令。`list` 仅列所选主题的标识、时间和版本，不默认输出正文。工具不解析 PDF、不判断认知、不修改主题文件、不发送消息或同步远程；客户端加载和后续实际使用分别核验。

## 冲突与恢复

- 保存需提供预期版本；不一致拒绝覆盖，重新读、比较并保留双方必要内容，不强制绕过。
- 保存使用同记录独占锁，先归档旧内容再原子替换当前记录。遇错重新 `read` 核验实际结果，不凭报错断定未写。
- 损坏记录不自动回退成较旧内容。核对归档与是否有更晚结果后，由维护者恢复；`--revision` 可读取已知归档。
- 意外终止可能遗留 `.lock`。确认进程已结束并核对文件后由维护者处理，不按时间自动抢锁。
- 归档包含同样的敏感信息；删除或迁移时一并处理当前、历史、草稿和外部备份。本工具不自动清理或保证其他副本已删除。

Git/Python 不可用、记录被跟踪、目标不是已忽略目录或存在不安全路径时停止。可继续当前讨论并说明未持久化，不能转写私人记录到公开主题正文。

## 再次进入

按当前问题和已选标识定位，多条候选时让本人选择必要标识，不默认最近记录。核对目标、来源可用性、授权、完成与未完成内容，再读当前主题。运行记录保留当时判断，主题承担当前专业认识；发现差异解释并核对，不静默覆盖。
