# next 复合路由与动词壳

> **何时读本文件**：执行 next，或 propose / apply / verify / 归档任一动词壳时读。
> 本文件是 valkyrja-spec 的动作规程，只写「怎么做」；触发条件、确认门槛与宪法以 SKILL.md 为准。
> 文中路径均相对技能根目录（`templates/…` 即技能目录下的 templates/）。

**next 复合路由**：现算当前流水线位置（磁盘 change 状态 + tasks 勾选 +
基线计划顺序，全部现算不信缓存），然后**执行下一个只读步骤，或产出下一步的
准备物**：

```
无在途 change                     → propose 壳（欠账门 → 交接段 → 经确认委托官方
                                    propose → 产后自动 pre-apply）
已 propose、未开工（tasks 零勾选） → 现跑 trace（pre-apply）+ 规划自检；都通过则当场
                                    出示 apply 确认（含「交给另一宿主」选项）
apply 进行中（tasks 部分勾选）     → 经确认续跑官方 apply
apply 完成（tasks 全勾选）         → verify 壳：委托官方 verify（若装了）
                                    → V4.9 + 治理核对清单 → 现跑 trace
                                    （pre-archive）
pre-archive 本次现跑通过           → 归档确认回显，确认后代跑 CLI → V6
```

**全部状态由磁盘现算**（artifacts 存在性 + tasks 勾选比例 + 计划顺序）——
不存在"上次已放行"这种可依赖的记忆：trace 只读、无 receipt，
放行只在现跑的这一刻成立，所以每个门位都是**现跑再过**，不贵且不会说谎。

verify 壳结束后若风险信号命中，给出复审三选一并附对应提示词：交另一宿主（本 change 由另一宿主交来时默认此项）、
本宿主新会话（本 change 全程在本宿主时默认此项，注明独立性较弱；项目以前用过几个宿主不算）、跳过；选定前不出示归档回显，选跳过即进入归档壳
（复审仍是建议，不拦归档）。同宿主子代理审查不算异宿主复审。

**next 永不免去任何确认**——它把你送到每道门前，你确认后它代跑门后的
委托，但门本身一道不少：委托官方 propose/apply、归档、基线修订等
一律照常回显等确认。多个 change 并行时先报告各自位置，请用户点名。

**动词壳（sequencing）**：propose / apply / verify / 归档四个动词一律以
壳形态执行——**门禁在前、确认在中、委托在后、产后自动检查**。
写入型委托（propose / apply / 归档）确认在中；**verify 是只读分析，
委托无需确认**，但产后补检照跑：① V4.9 源码依据引用完整性；
② 治理核对清单（人工项，不代实现）——design 规划的 repo 级机检测试
存在且绿（token 断言、单位禁令、样式清单核对等，执行力属仓库工具链，
宪法 8/技术正确性边界不破）、apply 新增公共对象已登记 arch inventory。
壳不改官方任何产物语义、不代写 proposal/design/代码，官方 skill 的
中途提问与 planning boundary 原样透传。诚实边界：用户直接调用官方 `openspec-*` 技能的
侧门依旧存在（explore 是合法用途，`openspec update` 会重生成官方入口），
壳是**约定级收口**——
把正道变成唯一顺手的路径，不是强制拦截；终审始终是 trace 机检与 CI。
