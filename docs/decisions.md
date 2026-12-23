# 设计决议

本日志只追加，不改写历史条目；推翻旧决策时新增一条记录并说明理由。

## v0 (2026-10-07, 仓库骨架)

1. **仓库职责**：只维护面向 agent 的 SilverBullet 知识库 Skill 与其评测，不维护 SilverBullet 服务部署。
2. **用户模型**：个人使用，云端 SilverBullet 是事实存储；agent 通过官方 `sb` CLI、Runtime API 和 Silversearch 读写与检索。
3. **结构策略**：笔记目录和元数据约定暂不固定，Skill 应依赖可发现的页面、标签和正文检索能力，而不是预设一套不可变目录。
4. **维护形态**：沿用 `feynman-lecture` 的最小结构：根 README、Skill 入口、追加式决策日志和独立评测目录。
5. **当前范围**：本次只建立仓库和占位文件；Skill 的触发、工具协议、查询封装、写入并发策略和评测用例留到下一阶段设计。

## v1 (2026-10-09, agent-native workflow)

1. **消费者**：Skill 面向 agent；API 返回必须被解释为 `status + evidence + next`，空结果、索引不可用和命令失败不能混为一谈。
2. **检索边界**：默认只检索顶层扁平 `Knowledge/`；Silversearch 负责全文召回，SLIQ 负责严格标签/元数据过滤，Runtime 或插件不可用时退回有界 `fs` 扫描。
3. **写入动作**：显式 `capture` 只创建新页面并使用 `--create`；显式 `update` 读取 revision 后使用 `--if-match`，冲突时重读而不是覆盖。
4. **元数据**：文档保留首个 H1，写入一个 `source`、一个 `type` 和一至三个 `topic` 标签；source 取项目名并回退到 `unknown`，type 初始支持 `experience`/`research` 且允许用户声明扩展。
5. **验证**：Skill 以 RED/GREEN/REFACTOR eval 验证完整链路，覆盖真实 SilverBullet 返回形状和 Agent 下一步选择。

## v2 (2026-11-27, scheduled maintainer boundary)

1. **两类写入者**：交互式 coding agent 保持 read-first，只在用户显式调用时 capture/update，绝不在任务中途自动打分或自动写入；经 owner 显式配置的专职定时维护者（如 Orca nightly bot）获准自动增量沉淀与合并（ADR 0002）。
2. **同一契约**：维护者沿用平铺 `Knowledge/`、`source/`/`type/`/`topic/` 标签、`--create`/`--if-match` 条件写与读回校验；不新增子目录，不放开 `--overwrite`，不自行发明 type。
3. **防覆盖人类编辑**：维护者只做追加式合并，不整页替换、不删改人工内容、不改路径；revision 冲突时跳过该页并在报告中记录 `revision_conflict`。
4. **事后汇报**：每次运行输出创建页、合并 diff、跳过的冲突与错误；无变更时显式报告 no-op。人类 on-the-loop，不设事前审批队列。
5. **触发意识**：Skill description 覆盖跨仓库工程心智模型、通用原则与已验证的 bash/外部工具/调试手法检索，用户未提 SilverBullet 时也应路由到本 skill。

## v3 (2026-12-23, Read-Me personal cognitive system memory)

1. **双根隔离**：在同一 SilverBullet Space、Git 版本控制、Silversearch/SLIQ 与 `sb` CLI 基底上新增独立顶层根 `Read-Me/`，与默认扁平 `Knowledge/` 严格隔离；默认 `Knowledge/` 检索与夜间维护 bot (`kb-nightly-distill`) 严禁越界读写 `Read-Me/` (ADR 0003)。
2. **两子目录单实体收敛**：以"能否改变 agent 对齐行为"为剃刀，将认知前沿收敛为模型的起始状态与失效边界而非独立目录，仅设 `Thinking/` (慢变元认知，无状态机) 与 `Models/` (个人心智模型与认知前沿合一，单文件原地演进 `open -> working -> solid`，含用户表述/桥接机制、失效边界/未解前沿、可选被推翻旧直觉、正文原生 `[[links]]` 与可选轻量溯源指针)，彻底消除跨目录双写漂移与类型化 YAML 关系负担。
3. **纯度闸门 (Purity Gate)**：所有写入 `Read-Me/` 的候选必须通过"六个月后在完全不同任务中仍能帮助 agent 对齐用户思维、避免冗余解释或定位真实认知前沿"测试；瞬时项目事实进 Hindsight，工程 CLI/调试手法进 `Knowledge/`，原始 PDF/书摘/页码进度留在外部插件缓存或会话态。
4. **严格人工闸门写入**：`Read-Me/` 不设定时维护者且禁止静默自动写入，仅允许用户显式调用或对外部缓冲区 (如 `book-reading`) 提炼出的候选增量明确确认后写入，沿用 `--create`、`--if-match` 与读回校验，严禁 `--overwrite`。
5. **单 Skill 渐进披露**：沿用单一 `silverbullet-kb` skill 入口与 dotfiles 双软链契约，通过 `skill/references/read-me-contract.md` 与 `skill/references/read-me-search.md` 按需披露 `Read-Me/` 协议并复用 `skill/references/sb-cli.md`，避免常驻上下文膨胀与 dotfiles 迁移摩擦。
