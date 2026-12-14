# SophieOS | Readme | Sophie 个人智能操作系统主仓

## 一、系统及仓库定位

SophieOS 是面向 Sophie 真实工作与生活实践的个人智能操作系统。当前首先支持公众号写作与交接，目标是减少多处改稿和重复搬运，让 Sophie 能持续掌握表达意图与内容判断，并把确认后的稿件可靠地交给协作者。

本仓是 SophieOS 的 Git 主仓，承载必要的个人工作上下文、实践主题认知、工作入口和协作约定；它不是完整系统本身，不等于 Agent、运行环境、团队服务或外部平台。

## 二、职责与非职责

本仓当前承担：

- 维护基于访谈整理且适合本仓可见范围的最小工作上下文，并注明来源与认识状态；
- 维护“公众号写作与交接”实践主题的认知入口及有关工作接续记录；
- 为 Sophie 及协作 Agent 提供任务入口、导航和本仓适用的协作规则；
- 记录实际接入的外部能力及其主源、访问和验证状态。

本仓当前不承担：

- 公众号平台、微信、飞书、得到、NAS 或其他外部服务的主维护职责；目前也未连接这些服务；
- 团队公众号规范、团队级流程或他人个人资料的主维护职责；
- 保存未经筛选的原始聊天、群聊、客户资料、凭据或不适合公开的个人材料；
- 代替 Sophie 作内容判断、决定对外发布或认定 Agent 已完成尚未执行的交接。

仓库当前为公开仓库。提交内容会对公众可见；这只是工程可见性，不改变 Sophie 对个人实践和内容的主体地位，也不意味着公众材料天然获得团队或第三方授权。

## 三、高层结构与外部关联

```text
SophieOS/
├── context/                 # 有来源的最小个人工作上下文
├── practice/topics/         # 实践主题及其认知结构
│   └── public-account-writing-and-handoff/
└── work/                    # 当前事项与接续入口
```

本仓参考以下 SuanhaiOS 认知资产，按快照 `acb79070f99ad1fa7b95caa98608aef3d8cabbc5` 固定引用；只采用其适用于 SophieOS 的模型语义和模板结构，不继承算海团队治理规则：

- [算海智能操作系统模型](https://github.com/suanhaitech/suanhaios/blob/acb79070f99ad1fa7b95caa98608aef3d8cabbc5/models/suanhai_intelligent_operating_system_model.md)
- [智能操作系统仓库目录模板及实例化说明](https://github.com/suanhaitech/suanhaios/blob/acb79070f99ad1fa7b95caa98608aef3d8cabbc5/templates/intelligent_operating_system/README.md)
- [算海实践主题模型](https://github.com/suanhaitech/suanhaios/blob/acb79070f99ad1fa7b95caa98608aef3d8cabbc5/models/suanhai_practice_topic_model.md)
- [实践主题认知资产参考目录模板](https://github.com/suanhaitech/suanhaios/blob/acb79070f99ad1fa7b95caa98608aef3d8cabbc5/templates/practice_topic/README.md)

## 四、使用及维护入口

- [从这里开始](START_HERE.md)：开始一项工作或接续上次工作。
- [本人工作上下文](context/owner.md)：访谈中的工作范围、当前目标和未知项。
- [公众号写作与交接](practice/topics/public-account-writing-and-handoff/README.md)：主题总体认识及其职责入口。
- [当前工作入口](work/README.md)：实际进度、等待条件和下一步。
- [Agent 协作入口](AGENTS.md)：本仓适用的任务路由、权限、执行和验证规则。

仓库管理员为 `ChaosTHL`、`xiongting316` 和 `weihuayi`。仓库 Admin 是 GitHub 工程权限，不代替 Sophie 对个人实践、表达和稿件的判断。使用 Agent 前应在实际客户端核验它是否读取本仓规则；连接或写入能力未经实测时，不得声称已具备。模型与模板依据更新时，先检查语义和实例结构影响，再决定是否调整本仓。
