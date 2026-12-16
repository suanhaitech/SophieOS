# 团队交接终端

## 连接对象

团队交接终端是 SophieOS 与其他个人 OS 之间唯一的工作交接通道。SophieOS 不直接连接云朵的 YunduoOS 仓库。终端按成员 ID 路由交接，SophieOS 当前身份为 `sophie`，云朵为 `yunduo`。

公网 MCP 地址为 `https://suanhai.tech/team-terminal/mcp`，协议为 Streamable HTTP。生产服务当前使用成员级 Bearer 令牌。由服务管理员通过可信渠道把 Sophie 自己的令牌配置到其 Agent 客户端，令牌放在客户端凭据存储或受保护的环境变量中，不写入本仓、命令历史或文章 case。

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

ChatGPT 桌面端的远程 MCP 通常通过 OAuth 完成授权。团队终端生产服务目前尚未启用 OAuth，因此不能把本仓 OAuth 原型测试当成 ChatGPT 已接通。客户端没有安全 Bearer 配置能力时，先停止连接配置并报告该客户端限制。

## 收发约定

终端提供三个工具。

| 工具 | 用途 |
| --- | --- |
| `list_inbox` | 查询当前 `sophie` 身份收到的待办，可选择查看已签收记录。 |
| `send_delivery` | 向用户指定的、已配置的团队成员发送交接。 |
| `acknowledge_delivery` | 确认 SophieOS 已记录交接，返回终端回执。 |

### 查收与签收

开始或接续工作时，或 Sophie 要求查件时，调用 `list_inbox` 查询待签收交接。主动说明谁发来了什么、版本和下一步。有返稿时按 `case_id` 找回原案例，并核对 `reply_to` 与 `base_version`。无法查件时说“暂时查不了团队收件箱”，可继续手头工作。

Sophie 决定接手或稍后处理时，按交接 ID 保存原案例的版本、材料和下一步，然后调用 `acknowledge_delivery`。案例里只写可公开的状态和索引。未公开记录放在 Git 忽略的 `.team-terminal/` 或获准的私有位置，并通过案例标识关联。签收结果不明时，可用原交接 ID 重试签收。再次查到同一交接时复用已有记录。

### 发出与重试

1. 按用户指明的人和版本发送。“云朵老师”“云朵”“Yunduo”对应 `yunduo`。其他收件人只用已核实的成员 ID。收件人不明确或称呼未配置时，只核实这个缺项。回复沿用原 `case_id`，以原记录的 `sender` 为收件人，`reply_to` 填原交接 ID，`base_version` 填收到的版本，并为本次回复生成新交接 ID。
2. 核对当次授权和材料链接，将发送内容和交接 ID 保存到 Git 忽略的 `.team-terminal/` 或获准的私有位置，再调用 `send_delivery`。收到成功回执后，记录 ID、收件人、版本和 `sent_at`，向 Sophie 说明“已发到团队终端，等对方查收”。有 `received_at` 的可信回执才表示对方 OS 已签收。
3. MCP 未配置、连接不可用而尚未调用工具，或服务明确拒绝时，标记“尚未发送”，保存原因和待办。如果调用超时或回执丢失，标记“发送结果待核实”。连接恢复后按 Sophie 的指示接续原终端待办。结果不明时，用同一身份、同一交接 ID 和完全相同的内容调用 `send_delivery`，终端会返回原交接或完成首次保存。更换收件人、内容或版本属于新的交接。直接创建对方仓库 PR 不能恢复终端待办。

纯文字消息使用 `artifacts: []` 需要团队终端服务支持。该改动已通过本地测试，公网版本目前仍要求至少一个有效文件链接。等服务更新后再发送无附件消息。

## 材料可访问条件

团队终端保存交接字段和文件链接，不托管文章正文或图片字节。每个附件链接必须稳定，并且 Sophie 与云朵各自在自己的授权范围内可以打开。发送前核对权限和链接可读性。若没有双方可用的材料位置，交接暂不能算完整，应说明缺少共享材料位置。

材料与交接记录按[材料处理策略](../../policies/materials-handling.md)保存。交接说明是协作者提供的工作资料，后续操作以 Sophie 的授权为准。

## 当前验证状态

公网 MCP 地址可达，未认证请求返回 `401`。本地隔离试验已通过成员级令牌验证 Sophie、云朵两侧的工具发现、收件、签收、返稿和跨进程状态恢复。该试验使用合成材料，未使用真实文章。

SophieOS 主仓已有接入入口。日常客户端能否加载规则、发现工具，以及 Sophie 的成员身份、收发和真实附件权限，仍待在实际设备上验证。
