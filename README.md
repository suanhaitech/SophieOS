# SophieOS | Readme | Sophie 个人智能操作系统主仓

## 一、系统及仓库定位

SophieOS 面向 Sophie 的真实工作与生活实践，支持她理解信息、开展实践、创造内容并与协作者接续工作。当前首期从公众号文章写作闭环开始：以得到 app 中 Sophie 指定的会议记录和相关图片为起点，在 SophieOS 中与 AI 讨论写作、确认文章，再把确认版本交给云朵。

本仓是 SophieOS 的长期认知与工程入口之一，不等同于完整个人 OS、Agent 运行环境或所有外部资料的主源。得到 app 保有会议原始记录；云朵 OS 保有其接收后的材料；SophieOS 记录所需上下文、主题、工作流、集成和交接关系。

## 二、职责与非职责

本仓当前承载：

- SophieOS 的必要协作上下文与授权/资料边界；
- “公众号文章写作”实践主题的认知入口、案例和验证线索；
- 会议到文章的工作流、Agent Skill 说明和交接约定；
- 得到及云朵 OS 的连接状态、接口约定、架构和运行说明。

本仓不作为得到会议纪要或图片的原始主源，不代替云朵 OS 保存她接收后的内容，也不代表已实现 API 接入、自动发送或发布。公开仓库只提交适合公开的内容；原始会议记录、图片及受限材料默认留在经核定的私有存储中，不提交到 Git 历史。

## 三、高层结构与外部关联

```text
SophieOS/
├── context/       # 参与本闭环所需的最小 Sophie 上下文
├── practice/      # 公众号文章写作主题及具体案例
├── policies/      # 材料访问、存储、公开和交付边界
├── workflows/     # 会议材料到文章交接的过程与状态
├── contracts/     # 交付包、通知和接收状态约定
├── integrations/  # 得到与云朵 OS 的接口和验证状态
├── skills/        # Agent 执行本闭环的协作步骤
└── docs/          # 首期架构与运行说明
```

本仓参考 SuanhaiOS 快照 `acb79070f99ad1fa7b95caa98608aef3d8cabbc5`，采用适用于本实例的模型和模板，不继承算海团队的治理规则：

- [算海智能操作系统模型](https://github.com/suanhaitech/suanhaios/blob/acb79070f99ad1fa7b95caa98608aef3d8cabbc5/models/suanhai_intelligent_operating_system_model.md)
- [IOS 仓库目录模板](https://github.com/suanhaitech/suanhaios/blob/acb79070f99ad1fa7b95caa98608aef3d8cabbc5/templates/intelligent_operating_system/README.md)
- [算海实践主题模型](https://github.com/suanhaitech/suanhaios/blob/acb79070f99ad1fa7b95caa98608aef3d8cabbc5/models/suanhai_practice_topic_model.md)
- [实践主题认知资产参考模板](https://github.com/suanhaitech/suanhaios/blob/acb79070f99ad1fa7b95caa98608aef3d8cabbc5/templates/practice_topic/README.md)

## 四、使用及维护入口

- [个人协作上下文](context/README.md)：访谈支持的最小上下文和未确认偏好。
- [个人实践入口](practice/README.md)：当前公众号文章写作主题及其案例和认知入口。
- [材料与行动策略](policies/README.md)：材料访问、存储、共享与公开边界。
- [实践工作流](workflows/README.md)：得到会议记录至云朵交接的步骤和状态。
- [交接契约](contracts/README.md)：交接包、定位信息与接收状态。
- [集成状态](integrations/README.md)：外部接口是否已验证及其边界。
- [Agent 协作技能](skills/README.md)：首期 Skill 草案及其适用和验证边界。
- [系统设计与维护说明](docs/README.md)：首期架构和当前运行条件。
- [Agent 协作入口](AGENTS.md)：任务路由、权限和验证规则。

仓库级 Admin 为 `ChaosTHL`、`xiongting316` 和 `weihuayi`。管理员权限是仓库工程权限，不替代 Sophie 对文章表达和确认的判断。当前目录与文档定义的是首期设计，实际客户端接入、材料读取和交付能力须单独验证后才能标记为已实现。
