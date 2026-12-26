# valkyrja-spec 开发治理层 · 设计记录

> 状态：**已在真实项目完成首次端到端闭环**（baseline → decompose → propose →
> trace → apply → verify → archive → V6 首跑 → rebaseline 联锁），并经全量
> 复审修复一轮。本文档记录设计决策及其依据；每条规则都注明来源——
> 是纸面推演、外部评审、还是真实运行踩出来的。

## 1. 定位：治理编排层，不是 OpenSpec 的替代品

设计前的关键调研结论（实测，非文档推断）：`openspec init --tools claude` 会按当前
profile 自动装官方 workflow skills（propose / apply / archive / explore 等）到项目
`.claude/`。**标准流程官方已经实现**。

因此本技能只做官方不做、也不该做的事：

| 官方负责 | 本技能负责 |
|---|---|
| change 目录创建、proposal/specs/design/tasks 生成 | Released PRD 消费与需求基线 |
| apply 实现、archive 合并 | change 划分裁决、追溯闭环、放行门禁 |
| validate 格式校验 | PRD ↔ spec 的语义追溯（validate 管不到的部分） |

宪法第 8 条「委托优先于重造」即源于此。**代价是必须接受官方 skill 的约束**
（planning boundary 强制回合边界、一次只建一个 change），不试图绕过——
它们与「人保留决策权」同向。

## 2. 三个机读契约

设计的核心是三个格式契约。**它们全部先手工实测再固化**（项目原则：格式契约先于工具）。

### 契约一：Requirement Authority（proposal.md 内）

```
## Requirement Authority
PRD-Release: <路径>
Baseline: <路径>
Covered-FRIDs: <逗号分隔>
```

**为什么放 proposal 而不是 config.yaml**（评审第二轮 P0）：`openspec/config.yaml`
是整个 OpenSpec root 的项目级配置，而一个仓库可能同时存在多个 DOMAIN 的 PRD。
把具体 PRD 路径写进 config，后建 change 的绑定会覆盖先建的——**串域**：
A 产品的 change 后续 apply 时读到 B 产品才是需求权威。PRD 绑定属于 change，不属于项目。

实测确认：proposal.md 增加此自定义节不影响 `openspec validate --strict`。

### 契约二：Sources 行（spec delta 与主 spec 内）

`### Requirement:` 标题的**下一行**必须是 `Sources: <FRID>[, <FRID>...]`。

**为什么是正文行而不是标题内嵌 ID**：MODIFIED delta 要求标题与主 spec 精确匹配，
把 ID 塞进标题会让「改需求标题文案」变成破坏性操作；放正文则标题可自由演进。
**为什么单行逗号分隔而非 PRD 那样的多行 bullet**：该行位于 Requirement 正文区内，
OpenSpec 会把它连同正文一并归属该 Requirement，多行 bullet 易与需求内容混淆。

四项实测（v1.9.0）：不触发 `validate --strict` 任何 issue；随 ADDED / MODIFIED
合并进主 spec；在 `show --json` 中为 `requirements[].text` 首行（CI 可首行正则提取）；
`openspec archive` CLI 自带合并实现，不依赖 sync skill 是否安装。

**历史 provenance 与当前 authority 的区分**（评审第三轮 P0）：需求 DEPRECATED 后，
「MODIFIED 必须保留既有 Sources」与「Sources 必须属于 active 集」两条规则直接对撞，
该 Requirement 无论怎么写都过不了 trace。分场景判定是唯一自洽解——
ADDED 全部必须 active∩included；MODIFIED 沿袭的旧 ID 只需 ∈ historical；
MODIFIED 本次新增的必须 active∩included。「本次新增」机器可判：
`delta Sources − 主 spec 同名 Requirement 的 Sources`。

### 契约三：addressed(change)（评审第三轮 P0，最隐蔽的一个）

**不得用「delta 的 Sources 并集」代表一个 change 处理了什么**——该并集在三种场景下
与事实不符：

| 场景 | 用并集的后果 |
|---|---|
| MODIFIED 保留历史 provenance ID | 历史 ID 被误判为范围蔓延，**永久假警报** |
| REMOVED（块内无 Sources 行） | 并集为 ∅，`Covered ⊆ ∅` 恒假，**正常删除型 change 永远无法放行** |
| RENAMED（同上） | 同上 |

因此按 delta 操作分别计算：ADDED 取 delta Sources；MODIFIED 取
`delta_sources − (main_sources − Covered)`；REMOVED / RENAMED 从主 spec 同名
（或 FROM 所指）Requirement 的 Sources **反查**。全部输入在盘上，现算不落盘。

## 3. FRID：一个术语挽救了三分之二的覆盖检查

评审第二轮 P0。原设计文本混用「REQ 集」指代四类正式需求，按字面实现 parser 会
只匹配 `REQ-*`。真实 PRD 的构成证明了危害：44 条需求里 REQ 只有 15 条，
**BR/SEC/NFR 占 29 条**——安全与性能需求会整类跳过覆盖检查，
造成「功能做完了、安全漏了、trace 依然 PASS」的假安全。

```
FRID = REQ | BR | SEC | NFR
```

全文所有覆盖检查、集合运算、追溯判定一律针对 FRID 全集。

## 4. 裁决集合的演化：从四类到六类

| 处置 | 集合 | 来源 |
|---|---|---|
| 直通 / 拆分 | `included` | 初始设计 |
| 延期 | `deferred` | 评审第二轮（原与「排除」混为一谈） |
| 非软件 | `non-software` | 评审第二轮 |
| **外部系统** | `external` | **真实运行发现** |
| 冲突 | `conflicted` | 初始设计（但集合代数漏了它，见下） |

**deferred 与 non-software 必须分开**：`non-software` 是「永久不需要 spec」，
`deferred` 是「仍欠一份实现」。合并会让延期项在覆盖对账中被当作已解释，长期静默遗忘。

**external 是真实 PRD 逼出来的**：一条需求可能是软件、但属于本仓之外的系统
（后台 CMS、CRM）。原五类无一能表达——判 `non-software` 会让跨系统欠账被永久免责，
判 `deferred` 又无法区分「本仓欠」与「别处在做」。

**混合体 FRID**（同批发现）：一条需求的行为点可能分属不同交付归属。解法是
**行为点层级标注交付归属，FRID 层级仍取单一处置**（只要有至少一个本仓软件行为点
即判 included），集合代数不破而混合事实不丢。

**自查发现的集合代数漏洞**：加入 deferred/non-software 后，V3.1 的漏裁决检查写成
`active ⊆ (included ∪ deferred ∪ non-software)`——**每条合法的「冲突」裁决都会被
误报为漏裁决**。这是与假安全相反方向的必然误报，同样毁掉 trace 可信度。

## 5. trace：放行门禁，不是格式检查器

**命名刻意与官方区分**：官方 `verify` workflow 判定「**实现代码**是否匹配 change
artifacts」；本技能的 `trace` 判定「**PRD ↔ spec** 的追溯闭环」。两种不同的一致性，
互补不互替。

检查分六组：V1 前提 / V2 PRD 侧（防 release 被手改）/ V3 基线对账 /
V4 delta 侧 / V5 委托官方 validate / V6 归档后。两个强制触发时机：apply 前、归档前。

**V6.2 的减法写法**（评审第三轮）：不得写成「active ⊆ 若干项之并，差集即缺口」——
`deferred`/`external`/`conflicted` 都是 active 子集且都不在覆盖侧，那样算出的差集
必然混入它们，把「已裁决延期」误报成「漏做」。必须显式做减法并分列**八块**
（首次真实 V6 增补第八块 Planned 未建——无此块时中途归档必报假 ERROR，
实测 29 条），只有 `unaccounted` 是 ERROR。公式权威版本见 trace-contract.md V6.2。

**V4.8 依据引用完整性**（arch 层设计时确立）：检查 design.md 的 `依据: DEC-*` /
`依据: ADEC-*` 指向的决策真实存在。定性为**引用完整性**检查（与 Sources 同族，
防 AI 编造权威），不是技术正确性检查——后者属 linter / 架构测试 / CI。

**放行规则**：任一 ERROR 不得放行；WARNING 可带裁决放行，裁决记入例外记录。
因此 V4.5 + V4.6 只在**无批准例外时**才等价于 `addressed == Covered`。

## 6. 与官方 skill 的冲突缓释

调研列出 12 条潜在冲突，真正会咬人的四条及对策：

| 冲突 | 对策 |
|---|---|
| propose 会重新追问 PRD 已定事项 | config.yaml 注入 context/rules。**但必须说明效力边界**：prompt 级建议，官方明文规定与内置指令冲突时以内置为准；真正保证在 trace 机检 |
| explore 可绕过治理层直接建 change | 不禁止（合法探索出口），但 status/trace 列为**计划外 change**，一律不得通过归档门禁 |
| `skip_specs: true` 是验证逃生口 | 视为需人工裁决的例外：trace 一律 ERROR，除非基线例外记录中已有裁决 |
| 官方 archive「警告从不阻塞」 | **归档改走 CLI**（`openspec archive`）——自带 validate→合并→退休→移动→失败回滚，不依赖 sync skill，且绕开「不阻塞」哲学 |

**诚实写明的能力边界**：用户直接调 `/opsx:archive` 或 CLI 时本技能**无法拦截**；
也**无法事后证明**某次归档当初是否跑过 trace（trace 只读、不写 receipt）。
`check` 能做的是重新验证归档产物现在是否仍满足契约——这与「当时是否放行过」是两回事。

## 7. 环境依赖的条件分支（实测修正）

评审曾建议「缺 sync workflow 就先跑 `openspec update`」。**实测推翻**：
`update` 按当前 profile 重新生成，profile 若排除了 sync，跑了也是空操作。
正确逻辑必须先判 profile：

```
openspec config get workflows
  ├── 含 sync 但文件缺失 → 产物过期，项目内 openspec update（不动全局）
  └── 不含 sync         → update 无效，唯一出口是改 profile（全局配置，需人确认）
```

同理适用于 `verify`。**verify 缺失比 sync 严重**：sync 缺失已由 CLI 归档绕过，
verify 缺失没有任何替代——闭环会缺「代码 ↔ artifacts」一段，必须显式告知后果。

## 8. 演进记录：每条规则的来源

| 轮次 | 发现 | 产出规则 |
|---|---|---|
| 初始设计 | 四项裁决（定位/追溯载体/init 前提/sync 处理） | 骨架 |
| 评审 1 | 追溯载体、委托边界确认 | — |
| 评审 2 | FRID 歧义；Authority 串域；rebaseline 纯 ID 比对的 false negative；historical vs active 对撞 | FRID 术语、Authority 移入 proposal、digest 五态、Sources 分场景 |
| 自查 | 集合代数漏 conflicted；官方 verify 撞名 | 补 conflicted、改名 trace |
| 评审 3 | addressed 的三个反例；RENAMED 误用 deprecated 门槛 | 契约三、V4.4a/b 拆分 |
| **真实运行** | external 处置缺失；混合体 FRID；FRID 跨 change 的部分完成盲区 | 第六处置、行为点级交付归属、decompose 划分纪律 |
| **首个 change 评审** | 精度稀释（阈值/字面值被软化）；拆分确认退化为信任 | 精度保真规则、拆分回显保底 |
| **首次 apply** | 技术栈/仓库布局在实现现场被临时决定且不留痕——arch 缺入口流程，spec 缺执法点 | V1.4（WARNING 级）：arch 工作区存在但缺 `foundational: stack/layout` ADEC 时告警；配套 valkyrja-arch 的 bootstrap 动作与奠基标记 |
| **原型评审引发的发版节流讨论** | 决而未发的 DEC 对下游不可见，新 change 会在已知过期的需求上启动；但逐条发版又致版本疲劳 | V2.5 发版欠账门限（用户设计）：欠账=round 晚于 release 的 DEC，非空则未开工 change ERROR（例外裁决出口，V4.7 同款）；在途 change 交 V4.0(a) 联锁接力。全面门限零语义判断，优于被否的「疑似影响面标注」方案——人工标注的失效是静默的。DISC 不触发门限：拍板（铸 DEC）才是欠账起点，防碎片化拍板 |
| **背书铸造时** | 背书 DEC 必然 round > release 却无可发内容——V2.5 会把每次视觉背书都当欠账拦住 propose，无限死锁 | DEC 可选标记 `frid-impact: none`（不改 FRID 语义的背书类/流程类决策）豁免欠账；信任边界=标记须在 decide 确认回显显式出示。首个实例：DEC-023 视觉基线背书 |
| **首单 propose 前** | 交接单预存粘贴段 = 派生值落盘：承袭后路径过期（v1.2 交接单仍指 v1.1，实拦一次）、提示永远缺 decompose 后才出生的权威（DEC-023 不在任何预存段里）；用户直问"这么多内容谁来写" | 交接单瘦身只存裁决字段；粘贴段改为**现算生成**（decompose 只读伴生）——人手写量归零，与 config 注入构成刻意双层冗余，trace 机检终审 |
| **首单 propose 后** | 用户问"怎么主动触发 trace"并提案：干脆把 propose/apply/archive 全包进自己的壳，门禁过了再调官方——传统代码的 facade 模式 | **三动词壳**（用户设计）：归档本就是壳（trace→确认→代跑 CLI），补齐 propose/apply 同款——门禁在前、确认在中、委托在后、产后自动检查；"怎么触发 trace"问题消解（内建于动词）。诚实边界保留：/opsx 侧门存在，约定级收口非强制。另修 trace.py V4.0 正则（Authority 块在文件末尾被误报缺块——首个真实 propose 即此形态，假阳性 ERROR） |
| **第二轮全量外部复审** | 半迁移态：主协议升级后脚本/安装器/模板/入口/README 七类镜像面未跟上——安装不带门禁脚本、trace.py 只实现契约的 ADDED 分支、壳与"交用户粘贴"两套互斥文本并存、next 依赖不可持久化的"已放行"状态、local-only 新旧规则打架、欠账豁免没进 status、背书 DEC 无跨 skill 名分 | trace.py 迁入 skill 自包含（安装即带）+ V4 全分支补齐（addressed/历史豁免/REMOVED/RENAMED）+ **7 场景合成夹具回归**（`tools/tests/`，--skip-cli 模式验集合代数层）；壳文本全链统一，next 全改磁盘现算态（每门现跑 trace，不记"上次放行"）；背书类权威通道成为宪法 1 的显式补充（准入=frid-impact 标记）；镜像面八处收口。教训定型：**协议升级必须连镜像面一起清点**——SKILL.md 之外，脚本/安装器/模板/命令/README 每处都是会漂移的载体 |
| **首次真实归档（V6 首跑）** | ① V6.2 七块减法漏「计划在册未建」——分阶段交付的每次中途归档必假 ERROR（实测 Unaccounted=29）；② 归档壳产后无提交提醒，apply/archive 33 个文件裸奔到外部复核才发现 | V6.2 增第八块 **Planned（未建）**（∩ 基线计划现算；V3.4 保证 included⊆计划故其合法为 0，Unaccounted 仍唯一 ERROR——实测补块后归 0，示例即用真实首跑数据）；归档壳产后清单加**提交提醒**（建议 message，不强制代跑）。"untested half 需要真实数据"的预言再次兑现 |
| **verify 环节接入** | 官方 verify 就位后，闭环最后一段（代码↔artifacts）无治理接线；且代码里的 `依据:` 注释无人核完整性 | **verify 壳**（第四动词，只读委托无需确认）+ **V4.9 源码依据引用完整性**（V4.8 延至 source/，冒号可选匹配、报扫描数；夹具正路径钉住）+ 治理核对清单（repo 机检测试绿 / inventory 登记——技术正确性仍归仓库工具链，边界不破） |
| **首轮后全量复审（17 agent 对抗验证 + 外部独立 review 交叉）** | 工具层六缺陷：① V4.8 只认半角冒号，全角幽灵依据静默放行（实测复现，V4.9 兜不到 design.md）；② 嵌套 capability 被 basename 压平——合规多级路径假 V4.3 ERROR，basename 碰撞时更产生假放行（外部 review 首报，官方 CLI 1.10.0 实测嵌套是归档保持的一等语义）；③ 无 DOMAIN 概念、同域双 active 静默取字典序最后；④ V3.5 一刀切 ERROR 拦停全线，与「探索态合法」矛盾，且 listdir 回退把杂散文件当 change；⑤ malformed 输入裸 traceback、CLI 未装即崩、工具故障与门禁共用退出码 1；⑥ V4.5 蔓延 WARNING 退出 0 且不查例外记录，CI 下静默绿灯（V2.5/V4.7 都查、唯它不查的实现缺口）。另有模板↔宪法矛盾（交接单注释仍要求预存 Authority 块）、frid-impact 无铸造模具、版本断言无上界 | CITE_RE 共用常量（冒号全半角可省）；capability 按 specs/ 下完整相对路径反查 + 契约新增「capability 身份」节；V1.3 DOMAIN 定位 + 域内唯一 active（多 active ERROR）；V3.5 分层（本 change ERROR / 他 change WARNING 探索态）+ 目录过滤；退出码 0/1/2 三分（2=工具故障）+ 顶层守卫 + `--stage` 报告头；V4.5/V4.7 例外查验与 V2.5 同构（关键词逐类隔离：欠账/蔓延/skip_specs/计划外）；V49_SKIP 去栈化（内置清单+点目录）；版本区间 [1.9,1.10] 上界 WARNING；模板三处收口（交接单只存裁决字段、处置登记位置口径、frid-impact 字段注释）；契约新增**机读常量表**；回归夹具 7→18 场景（含负面测试与多 DOMAIN 金丝雀）；D6 脱敏机检脚本（词表私有）；触发面收紧（工作区锚定 opt-in）。被证伪而**保留不动**的六项：V2.5 零语义门限、rebaseline 禁批量代改、V4.9 全仓扫描、config 探针、inventory、Q 扫描取号——每项的存在理由经对抗验证成立 |
| **第二轮 propose 后（用户读回显反馈）** | 确认回显代号密度过高：FRID/DEC/V 号/D 号裸奔，用户逐个查证成本过高，「结论」埋在集合运算之后 | 三技能确认节统一新增**回显可读性（代号不裸奔）**规则（三份逐字一致，漂移可 grep）：代号首次出现内联一句释义 + 权威文件相对路径（终端可点击）；释义现读现算不凭记忆（说错比裸奔更危险）；先归纳后证据（顶部总账 → 每条一句人话 → 细节进括号）；追问展开原文。只约束呈现，不放宽「回显必须包含」的完整性 |
| **消费仓无常驻护栏（用户提问「要不要 CLAUDE.md」）** | 全部护栏都依赖技能被触发；技能不触发时护栏为零——有人直接手改 `prd/releases/**`（协议明令不可变）或主 spec，没有任何机制在场，机检也只在跑 trace 时才发现后果。触发面收紧为工作区锚定 opt-in 后此缺口更大。实测：首个消费仓根目录既无 CLAUDE.md 也无 AGENTS.md，压力全被挤进 `openspec/config.yaml`（它只在官方 skill 的 prompt 内生效），并已漂进 initiative 专属路径——违反其自身头部禁令 | **消费仓 CLAUDE.md 治理块**：`templates/claude-guard-block.md`（三技能各一份、逐字一致、md5 可验，因技能可独立安装）+ 三处 SKILL.md 同款规则。设计要点：块内**只写归属与禁令、不复述任何协议规则、不写派生值**（否则又是一个会漂移的载体）；界定块 `valkyrja:begin/end` 幂等 upsert，已有文件只插块、不动其他内容，文件不存在只创建含块的文件（项目概述交给 `/init`，两边各写必打架）；写入是特权动作须回显确认；诚实标注 prompt 级非强制。**时机**＝首次落盘治理文件后 + 任何特权确认时发现块缺失（后者覆盖被外部工具抹掉与协议升级前的老项目——它们永远不会再经过任何「首次」）。配套：arch 的 bootstrap 探测既有规范时**跳过该块**，否则会把自己的产物当独立既有事实读回来（空白项目无其他事实稀释，最易踩） |
| **修订型 change 的纯改名（真实运行）** | 同一 delta 内 RENAMED + MODIFIED：OpenSpec 按 RENAMED → MODIFIED 合并且强制 MODIFIED 写新标题，V4.3 却按新标题反查主 spec，合法改名必报「主 spec 无同名」ERROR（V4.3 不在例外出口内，无从放行）；另实测 CLI 1.10 的 MODIFIED 不能丢或改 Scenario 名（按名计数，只能改内容） | V4.3 先扫本 delta 的 FROM/TO 配对，新标题查不到时经 FROM 反查旧条目（删既有 Sources、沿袭 historical 照旧按旧条目核）；三夹具钉正向、改名后删既有 Sources、无 RENAMED 的幽灵 MODIFIED（修复不放宽）。Scenario 名不可改记为 CLI 已知限制，不在 trace 内处理 |
| **Codex 适配（2026-10-06）** | 用户要求迁移；OpenSpec 官方支持表与本机 CLI 1.10.0 安装源码确认 Codex 是 `.agents/skills/` 的 skills-only；旧说明把所有缺 workflow 都引向 core，实际上 core 不含 verify；trace 按目录优先级可能调用错版本 | 当前会话宿主显式选 init/probe/委托，Codex 用 `$openspec-propose` / `$openspec-apply-change` / `$openspec-verify-change`；verify 补装必须选包含它的 custom profile。trace 先按当前加载 skill 的相对路径定位；护栏新增 AGENTS.md 模板，确认、planning boundary 与 PRD 唯一权威不放宽。安装契约验证不等于 Codex 模型真实项目闭环验证 |
| **Codex 路由烟测反馈（2026-10-06）** | 主任务的实际 gpt-6.1-sol 烟测观察：spec-negative 与 prd-negative 在检查 opt-in 前读取了 SKILL.md，虽未接管或写入，仍违反已有「不触发即不读」路由断言；原 description 的正向「必须使用」位于准入条件之前 | 三技能 description 前置轻量工作区/明确请求准入检查，准入失败明确不读技能、不接管、不提议初始化；保留原有正向触发信息与正文协议，评测判据不改。该记录只说明已观察到的失败与适配修订，重跑结果由实际烟测确认 |
| **Codex 适配复审（2026-10-06，外部评审 + 真实运行）** | Claude 侧复审 Codex 完成的迁移：护栏块拆成两个宿主各一份正文且无跨份测试；Codex 用 plugin 安装时注册名带 `valk:` 前缀（`codex debug prompt-input` 离线实测），模板里的 `$valkyrja-*` 只对复制安装成立；spec SKILL.md 新增的宿主细节与 compatibility 第一节同文 | 三技能共用一份 `templates/guard-block.md`，宿主只决定写 CLAUDE.md 还是 AGENTS.md，入口写稳定技能名、精确调用名只进 README；写入纪律补软链（回显解析后的真实路径、越出消费仓或权限不明即停、两文件同一真实文件只写一次）、旧版块只报告且修复单独确认、标记异常只报告；少见宿主分支与 trace 备用查找挪进 compatibility 第一节。常驻测试守模板一致、技能引用、三段共享文字与文档调用名；真实冒烟只作宿主行为证据，不当确定性保证 |
| **提交后复核（2026-10-06，外部评审）** | 三技能 SKILL.md 的护栏摘要漏了「有 AGENTS.md」条件，与模板在全新仓给出相反指令——又一次「同一规则有第二个副本」；反例只断言没调用 Skill，没断言没读技能文件 | SKILL.md 与 check 项只留指向 `templates/guard-block.md` 的指针，模板把 Claude 三种情况拆开写；三条反例补 Read 目标 SKILL.md 的 max 0 断言（arm: both）。空目录准入经评估维持现状 |
| **跨宿主交叉开发（2026-11-13，外部评审 + 用户裁决）** | 用户希望 Claude 与 Codex 按阶段分工、互相复审；外部提案设计了交接包 YAML、状态机、事件日志、路由配置与项目级 `.valkyrja/` 协调目录 | 只取两块真正缺的：apply 的「交给另一宿主」出口与建议性 review；change 目录即交接物、阶段仍由 `next` 现算，提案的平行协调层整体否决（理由见第 11 节）。真的做了复审就经确认在 tasks.md 末尾追加复审组（结论为普通文字、无发现也写，仅 A 类返工写成未勾选任务；「本技能不做什么」的唯一例外）；风险信号从 Authority / design / `.openspec.yaml` 现算；v1 由人复制提示词，不自动唤起另一宿主。归 valk 不归 valk-tools，不依赖 host-handoff |
| **OpenSpec 2.0 适配（2026-11-13，真实运行）** | 官方升到 2.0：技能统一进 `.agents/skills/`，Claude 侧改为软链；`/opsx:*` 删除、delivery 作废；1.13–1.16 多次收紧 `validate --strict`。V1.1 区间 [1.9,1.10] 已落后七个小版本 | 在隔离目录用 2.0.0 逐条复验兼容文档第六节（全部成立）+ 真实 CLI 链路单测通过 + Claude 经软链加载官方技能实测；区间上界抬到 2.0（端点实测、中间版按发布说明核对，如实标注）；`/opsx:*` 文字改为 2.0 写法并保留 1.x 兼容说明。顺带实测：追加到 tasks.md 的复审组被官方 apply 任务接口识别、结论文字不计进度——跨宿主设计最大的未知点在 CLI 层落地 |
| **跨宿主试点第一轮（2026-11-13～15，真实运行）** | 两个 change 走完 Claude 规划→Codex 实施→Claude 复审全程（含两次 B 类、两次 C 类暂停、一次 A 类返工）。暴露：交出与暂停提示词靠用户拼装、用错宿主调用名；复审建议放错位置、被 OMX 同宿主子代理顶替；复审被实施方关注清单带偏、审未提交工作区；规划文件替产品拍板（design 打折安全需求、tasks 把无背书候选写成必测）；trace 26 项全过而需求只交付一半；新建 capability 的 Purpose 不足 50 字符两道检查都没拦；智能体勾选了没做到的人工验证；对话里的非阻塞备注随压缩丢失 | `cross-host.md` 定型：暂停交回模板 + 「处理这份暂停报告」统一入口、恢复提示词、接手方调用名、交接点建议提交、复审提示词只给范围与权威、复审三选一（另一宿主 / 本宿主新会话 / 跳过，单宿主不被迫跨宿主）、返工核对算新一轮、**分流**（需后续动作的信息在会话结束前落到既有归宿，不另建交接文件——用户否决 handoff 文件方案：文件多了让两个 AI 迷惑）、人工验证不由智能体勾选、「无决策背书」语义澄清、已有权威可答的问题不走裁决。propose 壳新增**规划自检**（安全与非功能对照、验收行为来源、命令可执行性）；归档回显新增**未完成项核对**；trace 新增 **V4.10**（新建 capability 的 Purpose ≥ 50，CLI 口径实测）。更正一处误判：tasks.md 的 `## Workflow follow-up` 是官方 schema 的可选节 |
| **跨宿主试点第二轮（2026-11-15，真实运行）** | 从旧地基 tag 起步跑三个 change：Claude 规划→Codex 实施、Codex 规划→（Claude 自检拦截）→Codex 实施、全 Claude 单宿主。第一轮的改进大多生效（apply 零暂停、继承的安全需求缺陷在 propose 前被拦、复审两轮收敛并做变异验证、人工验证闭环、归档列未完成项、推送写进回显、Purpose 机检通过、单宿主下复审方拒绝顺手返工）。新暴露：规划自检在「布局 ADEC 根本没写命令」时无可对照而放过；勾选与实际执行的命令不一致；复审把「选一种工程做法」的约定空缺写成 A 类；交出选项只写在 cross-host.md、apply 壳本体没写，Codex 规划时没出示；「直接修正」越出 Covered-FRIDs（补「口令」的 MODIFIED 改了别的 change 负责的需求），trace 26 项全过——addressed 对只沿用原有 ID 的 MODIFIED 计为空；修正没单独提交，复审把经确认的修正误判为擅自修改；交接点提交只作建议时四个 change 有三个整批未提交；单宿主下复审默认项被项目历史带偏；记忆插件把第一轮决策注入新会话 | **V4.11** 覆盖范围外的 MODIFIED（与 V4.5 同构：无例外裁决 ERROR，关键词「沿袭修改」，夹具两场景钉住前缀名不串）；apply 壳本体写明「交给另一宿主」选项；规划自检第 3 项补「无命令即 C 类空缺」；cross-host.md：交接点由建议改为默认提议提交、直接修正单独提交并排除越出覆盖范围的情形、C 类边界（跨 change 约定才铸 ADEC）、暂停交回模板覆盖 apply 前的自检拦截、勾选按原文执行验证、复审分类自检与「磁盘上无法确认」、保护性返工须带可自检条件（如删掉保护后测试应失败）、复审组提交前可经确认改写、已勾选任务文字过时时注明以哪个权威为准、复审默认项按「本 change 是否由另一宿主交来」判定 |
| **0.14.0 发版前回归（2026-11-16，真实运行）** | 外部提醒：第二轮之后新增的规则（试点改进 31–45）未经任何真实运行就要发版，而第二轮已出现两次「规则写了、模型没照做」。从旧地基 tag 起步跑一个 change，方向 Codex 规划 → Claude 实施 → Codex 复审：apply 确认主动给出交出选项；无命令的布局 ADEC 在 propose 写 design 之前即被列为 C 类拦下；实施方两次交接前都主动提议提交并回显文件与提交信息；Claude 首次作为跨宿主接手方完成实施（先确认无其他写者、通读后经确认 decompose 收编越界条款、勾选时写明只验证了一半的差异）；复审默认交回来源宿主；复审 A 类均隔离复现、返工带「移除保护后测试应失败」的自检条件；交接点逐一提交，第 2 轮复审范围得以写成两个提交之间。新暴露：复审方把待确认的复审组与交回提示词放在同一条消息里，用户先贴了提示词，记录没写入；复审方写完记录后没有提议提交 | cross-host.md：复审记录「写入并提议提交之后才给交回提示词」；接手方先核对提交号与复审组确实在磁盘上，对不上就停下（该行为在规则写入前已被实施方自发做到） |
| **SKILL.md 瘦身（2026-11-16，0.14.1）** | 0.14.0 后 SKILL.md 达 717 行（超出 ~500 建议，且每次调用全文进上下文）；试点教训：规则只写在 reference 里时，模型执行到该动作时可能读不到（第二轮交出选项没出示即此因） | 只挪细节、不挪触发点：FRID 集合的理由、baseline 判定细则、decompose 与交接段成分、规划自检细则、rebaseline 图示与理由**原文逐字**移入新建 `references/planning-rules.md`，SKILL.md 各处保留「何时必须做什么」的结论并标「执行时必读」；与官方 skill 冲突缓释一节收为约束加指针，去掉与 compatibility 第三、四节重复的副本（第一纪律）。717 → 587 行；逐行核对除该节外所有删除行在新文件中原文可寻。共用段、V1–V6 摘要表、意图路由、特权确认、前提检测不动——它们几乎全是触发点。规则语义不变，模型行为未重跑评测 |
| **多宿主阶段一：按动作拆分（2026-12-11，纸面推演 + 外部评审）** | SKILL.md 45,482 字节，超出 Antigravity 的 24,000 字节加载上限近一倍；0.14.1 的瘦身只挪细节、未重跑评测 | 各动作规程、前提检测、next 与动词壳细节逐字移入 `references/actions/`，契约一～三与产物落点理由移入 `references/contracts.md`，跨宿主一节并入 `cross-host.md`，各特权动作的回显字段归各自规程；主文件保留宪法、FRID、路由表（含「执行前必读」「何时必须停」）、特权确认总表（归档放行整行保留）、next「永不免去任何确认」、V1–V6 摘要表与放行规则；正文调用名改裸名，`openspec-compatibility.md` 作为 OpenSpec 版本兼容事实豁免调用名门禁、当前调用形态只在宿主表。45,482 → 22,013 字节；新增归档门禁用例。详见 `docs/design/multi-host.md` |
| **多宿主阶段二：治理块迁移（2026-12-11，纸面推演 + 真实冒烟）** | CLAUDE.md 与 AGENTS.md 各写一份块会漂移 | 正文只写仓根 AGENTS.md，Claude 经 `.claude/rules/valkyrja.md` 读到，CLAUDE.md 不改；新增 `tools/guard_check.py`，check 改为调用它；Claude/Codex 真实冒烟通过（Claude 的 `.claude/` 写入需用户放行）。详见 `docs/design/multi-host.md` §14 |
| **回显形状（2026-12-15，0.17.0）** | 同 valkyrja-prd.md 同日行 | 「回显可读性」段改为指向共享文件 `references/echo.md`（三技能逐字相同的指针段）；路由表不动。依据与评测结果见 valkyrja-prd.md 宿主演进记录同日行，不在此复述 |
| **OpenSpec 2.4.1（2026-12-25，真实运行）** | 默认全局安装，隔离配置目录仍会写入全局技能。已有 change 时 2.0.0 与 2.4.1 缺少 `--change` 均报错 | 兼容上限扩至 2.4.1，V1.1 按补丁版本比较，测试显式使用项目作用域。版本证据及限制见 `openspec-compatibility.md` |
| **Apply 连续执行与恢复（2026-12-25，真实运行）** | 试点仓人工验收暂挂后，逐项改写规划、提交、再授权。先确认执行范围、后发现已知依赖冲突，又改了一轮规划 | `references/actions/shells.md` 明确同次委托范围和恢复条件，暂停时集中盘点依赖与裁决。脱敏用例见 `evals/apply-recovery/`，多轮复跑方法见 `evals/README.md` |
| **安装影响与 Apply 边界（2026-12-25，外部评审、真实运行）** | 项目级安装仍可能改用户配置。trace 放行时官方指令仍可能包含额外动作或配置错误。恢复建议曾在裁决前要求分批开工 | 兼容说明区分安装和迁移，真实 CLI 测试隔离用户目录。委托官方技能前核对生命周期指令，交接及返工传递限制，待裁决时仅提供条件性安排。详见 `references/actions/shells.md` 与 `references/cross-host.md` |
| **委托目标与交接（2026-12-25，外部评审、真实运行）** | 本地与外部 store 的同名 change 均可返回 ready，原门禁只核本地。接手方缺少核对现场的依据 | V1.2 绑定本地物理根和 change。交出与恢复携带基准和工作区信息。归档兼容说明区分官方内联合并能力与 valk 委托限制 |
| **Codex 主提示词截断（2026-12-26，真实运行反馈）** | 调用 spec 时出现正文截断警告 | Codex 0.180.0 插件调用实测仅注入前 8,000 字节。入口保留宪法、确认原则及 trace 摘要，自动读取 workflow.md 获取路由与动作清单。spec 整文件维护预算收紧至 7,600 字节。 |

其中「首个 change 评审」一行的两项产出是这份记录里最值钱的部分：

**精度保真**——原设计只有单向的 WHAT/HOW 分离（挡实现细节混入），
执行者会把「禁技术名词」过度泛化到数字与字面值，把 PRD 钉死的阈值软化成
「达到上限」。**这类缺陷格式全对、能穿过 validate 与全部集合机检**。
补上对称的反向规则，判据是「这个值换掉，验收会不会失败」。

**拆分回显保底**——baseline 确认只出示提取物、不对照 PRD 原文，
真实案例中原文 7 条对提取 7 条、**数量相同但内容错位**（一条被静默丢弃、
另一条被拆二补位），穿过了 AI 提取、人工确认、trace 22 项检查三道关，
最终由独立外部评审接住。教训：**两层人工确认如果审的是同一份派生物，
就不构成冗余——审核者必须看到源头，不是摘要。**

## 9. 文件结构：progressive disclosure

SKILL.md 曾达 685 行（超出 Claude Code 对 SKILL.md 的 ~500 行建议值，
且全文每次调用都进上下文）。按**「何时需要」而非「内容归类」**切分：

| 文件 | 内容 | 何时加载 |
|---|---|---|
| `SKILL.md` | 宪法、宿主适配、trace 摘要、确认原则与规程入口 | 每次调用 |
| `references/workflow.md` | 术语与集合、启动仪式、契约摘要、意图路由、特权确认清单与对外接口 | 进入技能后完整读取，读不全时停止受影响的动作 |
| `references/actions/` | 各动作的执行步骤和停止条件 | 根据意图路由表读取 |
| `references/trace-contract.md` | 契约二/三完整规则与算法、V1–V6 检查清单 | 执行 trace / check 时 |
| `references/openspec-compatibility.md` | 环境前提条件分支、归档路径、config 注入、官方 skill 冲突缓释、实测行为清单 | 前提检测异常 / 归档 / 写 config 时 |
| `references/cross-host.md` | 交出 apply、偏差归口、review 与返工回流 | 交给另一宿主 / 复审 / 实施中遇到疑似规格空缺或契约冲突时 |
| `references/planning-rules.md` | FRID 集合的理由、baseline 判定细则、decompose 与交接段、规划自检细则、rebaseline 图示与理由 | 执行 baseline / decompose / propose / rebaseline 时 |

切分原则：**摘要留在 SKILL.md，判定细节进 reference**——路由与确认阶段
需要知道「有这条规则」，只有真正执行判定时才需要「规则的完整形式」。
V1–V6 检查项按 `references/trace-contract.md` 头部的三载体同步提醒维护。

## 10. 未验证区域（诚实清单）

真实运行已覆盖 baseline → decompose → propose → trace → apply → verify →
archive → V6 首跑 → rebaseline 联锁全链；`addressed()` 的 MODIFIED / REMOVED /
RENAMED 分支已有合成夹具回归（18 场景）。以下仍未在真实数据上跑过：

- 退休型 change 与 `deprecated` 集合的真实归档（夹具已覆盖判定逻辑）
- capability 退休删除的放行回显（需 `retire_capabilities: true` 场景）
- 多 DOMAIN 仓库的真实并行（V1.3 域定位已有夹具，缺真实项目）
- 跨宿主两轮试点（2026-11-13～15）已在真实运行中覆盖：两个方向的交出与规划自检拦截、暂停交回与裁决恢复、
  复审三轮收敛与返工回流、单宿主（全 Claude）流程。仍未实测：Claude 作为跨宿主接手方完成实施
  （第二轮该段被用户改回 Codex 实施；**0.14.0 发版前回归已补测通过**），以及 Codex 单宿主全流程（仅有 `evals/run_codex.py` 的路由冒烟）。
  0.14.0 的跨宿主规则中，「暂停交回」用于 apply 前自检拦截的格式、越出覆盖范围的直接修正（V4.11 的真实触发）在回归中未被触发；
  回归后新增的两条（复审记录写入后才给交回提示词、接手方先核对现场）尚未单独复测

## 11. 跨宿主交叉开发（2026-11-13）

来源：外部评审（一份 Claude × Codex 混合模式提案，未入库）+ 用户三项裁决。
目标是让两个宿主按阶段分工、互相复审，而任一宿主仍可单独跑完全程。

**采纳**

| 内容 | 落点 |
|---|---|
| apply 可交给另一宿主：交出方只读盘点、输出带精确调用名的提示词、停止写入；接手方现场重跑 pre-apply 并重新确认 | apply 确认回显新增选项 |
| 偏差三分类：A 实施缺陷 / B 规格空缺 / C 技术契约冲突，拿不准按 B/C | 归口到既有的 prd、arch 流程，不新增通道 |
| 风险驱动的复审建议：覆盖 SEC/NFR、引用共享契约、capability 退休 | 从磁盘现算，不设可手填（可被调低）的风险等级 |
| 复审方只读、不改代码；不拿实施方的自评当证据；每次真实复审在 tasks.md 留复审组 | review 动作 |

跨宿主动作由 `references/workflow.md` 路由，细则见 `valk/skills/valkyrja-spec/references/cross-host.md`。

**否决**

| 提案内容 | 否决理由 |
|---|---|
| Change Packet YAML（契约引用、任务范围、权限） | OpenSpec change 目录已承载同一信息，YAML 会成为第二个可独立演化的副本 |
| Hybrid 状态机与事件日志 | `next` 全部磁盘现算、trace 无 receipt；落盘状态就是本仓已拆除过一次的「上次已放行」 |
| `config.yaml` 路由配置、`.valkyrja/` 目录、writer lease | 一句「apply 交给谁」足够；写权限由宿主沙箱管；锁在约定级协议里给不出真实保证 |
| 复审作为高风险 change 的归档硬门禁 | 需要可证明「复审做过」的回执，与 trace 只读无 receipt 冲突；AI 自写的「已复审」勾选只是记录、不是证明 |
| 预写或补写「已复审」占位、以勾选项表示复审完成 | 占位不对应真实复审；勾选项会被当成待办进度。复审记录只在真的做完时写，结论用普通文字 |
| 放进 valk-tools 或依赖 host-handoff | 交出与复审是阶段语义，归 valk；host-handoff 仍是可选的通用状态核验 |
| 自动唤起另一宿主 | v1 由人复制提示词，保持每次换手都经过人 |

**三项用户裁决**：复审返工以 tasks.md 未勾选任务回流（而非新增 review 文件）；
归 valk；v1 人工复制提示词。另：复审只作建议、不拦归档；**只要真的做了复审就写记录，
无发现也写**——这样涉及安全的 change 事后能从文件看出审没审过；记录是痕迹，不是正确性证明。

**试点第一轮后的调整（2026-11-15）**：见第 8 节「跨宿主试点第一轮」一行。其中两项改变了本节原裁决的细节：
复审不再一律推荐另一宿主，改为三选一（单宿主默认本宿主新会话）；复审完整报告不落文件，需要后续动作的信息分流到既有归宿。

**试点第二轮后的现状（2026-11-15）**：见第 8 节「跨宿主试点第二轮」一行；仍未实测的部分见第 10 节最后一条。
