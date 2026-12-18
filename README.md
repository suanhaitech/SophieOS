# SophieOS | Readme | Sophie 个人智能操作系统主仓

## 一、系统及仓库定位

SophieOS 面向 Sophie 的真实工作与生活实践，支持她理解信息、开展实践、创造内容并与协作者接续工作。

本仓是 SophieOS 的 Git 主仓，组织长期认知与工程资产，并为人和 Agent 提供工作入口。外部工具和服务各自维护其原始资料及运行能力。

## 二、职责与非职责

本仓维护下列长期资产。

- SophieOS 的必要协作上下文与授权/资料边界；
- 实践主题认知、案例入口与检验线索。
- 实践工作流、Agent 协作技能、专项策略和契约。
- 外部连接说明与系统设计文档。

公开仓库保存适合公开的内容，受限资料由有权维护的来源或经核定的私有存储承载。相关判断依据见[材料处理策略](policies/README.md)。

## 三、高层结构与外部关联

```text
SophieOS/
├── context/       # 跨任务复用的个人协作背景
├── practice/      # 实践主题、案例与检验
├── policies/      # 专项取舍策略
├── workflows/     # 可复用的实践流程
├── contracts/     # 协作、执行与合规契约
├── integrations/  # 外部连接与验证状态
├── skills/        # Agent 协作技能
├── guides/        # 按需选择的实践与认知支持方法
├── docs/          # 系统设计与维护说明
├── scripts/       # 可重复调用的确定性工具
└── tests/         # 工具行为测试
```

本仓参考 SuanhaiOS 快照 `acb79070f99ad1fa7b95caa98608aef3d8cabbc5`，采用适用于本实例的模型和模板，不继承算海团队的治理规则：

- [算海智能操作系统模型](https://github.com/suanhaitech/suanhaios/blob/acb79070f99ad1fa7b95caa98608aef3d8cabbc5/models/suanhai_intelligent_operating_system_model.md)
- [IOS 仓库目录模板](https://github.com/suanhaitech/suanhaios/blob/acb79070f99ad1fa7b95caa98608aef3d8cabbc5/templates/intelligent_operating_system/README.md)
- [算海实践主题模型](https://github.com/suanhaitech/suanhaios/blob/acb79070f99ad1fa7b95caa98608aef3d8cabbc5/models/suanhai_practice_topic_model.md)
- [实践主题认知资产参考模板](https://github.com/suanhaitech/suanhaios/blob/acb79070f99ad1fa7b95caa98608aef3d8cabbc5/templates/practice_topic/README.md)

## 四、使用及维护入口

- [个人协作上下文](context/README.md)：访谈支持的最小上下文和未确认偏好。
- [个人实践入口](practice/README.md)：公众号文章写作、算海新业务探索等实践主题及其案例和认知入口。
- [专项策略](policies/README.md)
- [实践工作流](workflows/README.md)
- [协作、执行与合规契约](contracts/README.md)
- [集成状态](integrations/README.md)：外部接口是否已验证及其边界。
- [Agent 协作技能](skills/README.md)
- [系统设计与维护说明](docs/README.md)
- [更新检查工作流](workflows/sophieos-updates.md)：在开始工作前识别并接入主仓更新。
- [更新检查工具](scripts/sophieos-update.py)：在线比较当前分支并在安全条件满足时接入更新。
- [更新检查测试](tests/test_sophieos_update.py)：用临时本地仓库验证更新发现、保护和分叉处理。
- [Agent 协作入口](AGENTS.md)：任务路由、权限和验证规则。
- [主题认知技能](skills/topic-cognition/SKILL.md)与[认知讨论指南](guides/topic-cognition.md)：从历史材料、当前问题和反馈进入理解深化与主题维护。
- [本地讨论接续](docs/practice-discussion-records.md)：获准进度的本机保存、版本比较与恢复；不提供云端同步或专业判断。

## 五、当前实践

首期围绕[公众号文章写作](practice/topics/public-account-writing/README.md)展开。其目标是使用 Sophie 指定的会议记录与图片，与 AI 共同写作，在 Sophie 确认后交给云朵。接入与验收状态见[首期架构方案](docs/architecture/phase-one.md)。

新增[算海新业务探索——组织智能化与行业智能操作系统](practice/topics/suanhai-business-exploration/README.md)，围绕真实行业问题积累实践认知，首个候选案例为服装零售智能经营。当前尚未正式立项，业务与技术价值待检验。

仓库级 Admin 为 `ChaosTHL`、`xiongting316` 和 `weihuayi`。Sophie 负责本人实践中的表达与内容确认。
