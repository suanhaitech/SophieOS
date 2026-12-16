# 团队交接终端

## 连接对象

团队交接终端是 SophieOS 与其他个人 OS 之间唯一的工作交接通道。SophieOS 不直接连接云朵的 YunduoOS 仓库。终端按成员 ID 路由交接，SophieOS 当前身份为 `sophie`，云朵为 `yunduo`。

公网 MCP 地址为 `https://suanhai.tech/team-terminal/mcp`，协议为 Streamable HTTP。生产服务当前使用成员级 Bearer 令牌。由服务管理员通过可信渠道把 Sophie 自己的令牌配置到其 Agent 客户端，令牌放在客户端凭据存储或受保护的环境变量中，不写入本仓、命令历史或文章 case。

## 首次连接与重新授权

Sophie 明确要求连接、查件或发送交接时，先检查当前客户端能否使用团队终端工具。已有连接可用时直接继续。首次需要配置时，用日常语言说明原因和用途，例如“这篇稿子已准备好。第一次用团队交接，需要在你用的 AI 客户端里开通自己的团队收件箱，之后就能继续把这版交给云朵。”

1. **工具未配置或未加载。** 确认 Sophie 正在用哪个客户端，按[客户端配置](#agent-客户端配置)协助添加团队终端地址及凭据引用。需要成员凭据时，引导 Sophie 通过团队管理员提供的渠道完成个人凭据配置。配置权限需要在她的客户端或设备上完成，凭据只进入受保护的配置位置，聊天中只核对完成情况。
2. **终端返回 `401`。** 核对客户端是否已加载正确的连接设置、是否绑定 Sophie 自己的成员凭据。缺失或失效时，引导她按同一方式重新配置，由团队管理员处理需补发或更换的凭据。网络超时或服务暂时不可用时，按连接故障处理，并保留原任务。
3. **确认连接并接续。** 核对成员凭据的配置归属后调用 `list_inbox`，成功返回即确认收件箱可访问，再核对原任务需要的工具已加载。仅查件时直接反馈收件状态。原任务是发送时，从已保存的交接记录恢复，沿用已指定的收件人、案例、版本和材料。Sophie 已明确授权同一份交接并完成配置后，可继续原操作。先前发送结果不明的，使用原 ID 和原内容重试。

当前线上身份配置由成员凭据完成。飞书网页登录需团队终端上线 OAuth 后，才由客户端发起浏览器授权。该方式上线后，由 Sophie 在可信登录页完成本人确认，再回到客户端查件和接续。

### ChatGPT 桌面端的当前生产接入（个人 Bearer 令牌）

ChatGPT 桌面应用的 MCP 设置运行在 Codex 主机上，官方支持 Streamable HTTP 和 Bearer 认证。当前生产 OAuth 尚未部署，但如果团队终端管理员已给测试成员配置权限并通过可信渠道发放个人令牌，可以先用本机系统凭据管理器完成桌面端验证。

1. 将令牌存入系统凭据库。Windows 在 **凭据管理器 → Windows 凭据 → 添加普通凭据** 中添加：网络地址 `sophieos-team-terminal:<成员 ID>`、用户名为管理员配置的成员 ID、密码为单独发放的个人令牌。每个成员使用独立目标名，避免覆盖他人凭据。macOS 在 **钥匙串访问**中新建通用密码项目，服务名称用 `sophieos-team-terminal`、账户用该成员 ID、密码用个人令牌。不要把令牌发到 ChatGPT 对话、仓库、配置文件或命令行参数中。员工身份不会自动获得终端访问权；管理员必须已为该 ID 开通成员权限。
2. 在 SophieOS 本机检出目录中找到 `scripts/team-terminal-keychain-header.py`，打开 Codex 主机配置 `~/.codex/config.toml`，加入下面配置并把脚本路径和成员 ID 替换为本机实际值：

```toml
[mcp_servers.team_terminal]
url = "https://suanhai.tech/team-terminal/mcp"
http_headers_helper = 'python "C:/Users/<you>/SophieOS/scripts/team-terminal-keychain-header.py" --member-id <member-id>'
```

macOS 上将 helper 改为 `python3 /Users/<you>/SophieOS/scripts/team-terminal-keychain-header.py --member-id <member-id>`。该助手只在本机从系统凭据库取出令牌，向 MCP 主机进程输出 Authorization 请求头；配置文件只保存脚本路径和成员 ID。不要手动运行该助手，因为它的标准输出包含认证请求头。保存后完全退出并重启 ChatGPT 桌面应用，在 MCP 服务器列表确认 `team_terminal` 可用，再要求 AI 调用 `list_inbox`。

成功返回且只看到当前测试成员自己的收件箱，证明该桌面端已用该成员身份认证。工具发现和 `list_inbox` 完成后，先停止在只读验证，不发送或签收任何交接。

若由产品负责人或其他成员代测，将 `--member-id sophie` 和钥匙串账户改为管理员分配给该测试者的成员 ID，并使用该测试者自己的令牌。这样验证的是该成员身份和该成员的收件箱隔离；没有为该账号开通成员映射时，应由管理员处理授权，不能借用 Sophie 或其他成员的令牌。令牌无法读取或服务返回 401 时，先检查钥匙串条目的服务名/账户名及是否已重启桌面端，再让管理员核验令牌状态。

### ChatGPT 桌面端（Codex 主机）

ChatGPT 桌面应用内的 MCP 服务器设置属于 Codex 主机配置；它与 ChatGPT 网页版的插件连接方式不同。按 OpenAI 当前 MCP 指引，在桌面端打开 **Settings → MCP servers → Add server**，名称填 `team_terminal`，连接类型选 **Streamable HTTP**，地址填 `https://suanhai.tech/team-terminal/mcp`，保存后重启该主机。出现 OAuth 登录提示时选择 **Authenticate**，在浏览器中确认“团队交接”权限，并使用 Sophie 本人的团队身份登录。

认证成功后，在桌面端的 MCP 服务器列表确认服务已启用，并在聊天中让 AI 调用 `list_inbox`。验收需同时确认：授权页和令牌交换完成；`list_inbox` 读取的是 Sophie 的收件箱；`send_delivery` 与 `acknowledge_delivery` 三个工具可发现。发送交接和确认签收属于写操作，真实交付时仍需 Sophie 明确指定对象、材料和动作。

OAuth 浏览器授权是后续目标，不是当前桌面端认证的前置条件。待服务管理员部署真实身份提供方配置并通过研发仓中的 `check_chatgpt_oauth.py` 后，可在 MCP 设置中移除本地 Bearer helper 并选择 **Authenticate** 完成 OAuth 验收；OAuth 成功后应由上游登录身份映射到 Sophie，而不再依赖本机成员令牌。

## Agent 客户端配置

Codex 的 MCP 配置可使用：

```toml
[mcp_servers.team_terminal]
url = "https://suanhai.tech/team-terminal/mcp"
bearer_token_env_var = "TEAM_TERMINAL_TOKEN"
```

在启动 Codex 的受保护环境中配置 Sophie 的 `TEAM_TERMINAL_TOKEN`。DSH 使用其 MCP 客户端的 Streamable HTTP 和自定义 `Authorization` 请求头，令牌由客户端运行环境注入。不要把令牌值写到 DSH 配置文件。

DSH 的连接配置字段示例：

```yaml
- insert:
    - id: team-terminal-mcp
      name: '@deepseek-ai/dsh-mcp-client'
      config:
        serverName: team_terminal
        transport: streamable-http
        url: https://suanhai.tech/team-terminal/mcp
        headers:
          Authorization: !!js '`Bearer ${process.env.TEAM_TERMINAL_TOKEN}`'
```

修改 MCP 配置并将 Sophie 令牌安全地注入 DSH 进程环境后，重启 Agent 并检查是否发现 `list_inbox`、`send_delivery`、`acknowledge_delivery` 三个工具。配置文件只引用环境变量，不放令牌值。

只支持浏览器 OAuth 的客户端需等待团队终端启用该方式。给 Sophie 说明这一客户端的连接条件，并将原交接保留为待办。

## 收发约定

终端提供三个工具。

| 工具 | 用途 |
| --- | --- |
| `list_inbox` | 查询当前 `sophie` 身份收到的待办，可选择查看已签收记录。 |
| `send_delivery` | 向用户指定的、已配置的团队成员发送交接。 |
| `acknowledge_delivery` | 确认 SophieOS 已记录交接，返回终端回执。 |

### 查收与签收

开始或接续工作时，或 Sophie 要求查件时，调用 `list_inbox` 查询待签收交接。主动说明谁发来了什么、版本和下一步。有返稿时按 `case_id` 找回原案例，并核对 `reply_to` 与 `base_version`。Sophie 主动查件而遇到连接配置或身份问题时，按[首次连接与重新授权](#首次连接与重新授权)引导。日常查件暂时不可用时，简短告知，可继续手头工作。

Sophie 决定接手或稍后处理时，按交接 ID 保存原案例的版本、材料和下一步，然后调用 `acknowledge_delivery`。案例里只写可公开的状态和索引。未公开记录放在 Git 忽略的 `.team-terminal/` 或获准的私有位置，并通过案例标识关联。签收结果不明时，可用原交接 ID 重试签收。再次查到同一交接时复用已有记录。

### 发出与重试

1. 按用户指明的人和版本发送。“云朵老师”“云朵”“Yunduo”对应 `yunduo`。其他收件人只用已核实的成员 ID。收件人不明确或称呼未配置时，只核实这个缺项。回复沿用原 `case_id`，以原记录的 `sender` 为收件人，`reply_to` 填原交接 ID，`base_version` 填收到的版本，并为本次回复生成新交接 ID。
2. 核对当次授权和材料链接，将发送内容和交接 ID 保存到 Git 忽略的 `.team-terminal/` 或获准的私有位置。若连接缺失或身份校验失败，按[首次连接与重新授权](#首次连接与重新授权)接续。使用已验证的连接调用 `send_delivery`。成功后记录 ID、收件人、版本和 `sent_at`，向 Sophie 说明“已发到团队终端，等对方查收”。有 `received_at` 的可信回执才表示对方 OS 已签收。
3. MCP 未配置、连接不可用而尚未调用工具，或服务明确拒绝时，标记“尚未发送”，保存原因和待办。如果调用超时或回执丢失，标记“发送结果待核实”。连接恢复后按 Sophie 的指示接续原终端待办。结果不明时，用同一身份、同一交接 ID 和完全相同的内容调用 `send_delivery`，终端会返回原交接或完成首次保存。更换收件人、内容或版本属于新的交接。直接创建对方仓库 PR 不能恢复终端待办。

## 材料可访问条件

每次交接须附至少一个正文或附件链接，交接说明和下一步随材料发送。

团队终端保存交接字段和文件链接，不托管文章正文或图片字节。每个附件链接必须稳定，并且 Sophie 与云朵各自在自己的授权范围内可以打开。发送前核对权限和链接可读性。若没有双方可用的材料位置，交接暂不能算完整，应说明缺少共享材料位置。

材料与交接记录按[材料处理策略](../../policies/materials-handling.md)保存。交接说明是协作者提供的工作资料，后续操作以 Sophie 的授权为准。

## 当前验证状态

公网 MCP 地址可达，未认证请求返回 `401`。本地隔离试验已通过成员级令牌验证 Sophie、云朵两侧的工具发现、收件、签收、返稿和跨进程状态恢复。该试验使用合成材料，未使用真实文章。

SophieOS 主仓已有接入入口。日常客户端能否加载规则、发现工具，以及 Sophie 的成员身份、收发和真实附件权限，仍待在实际设备上验证。
