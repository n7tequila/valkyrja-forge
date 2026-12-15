# 多宿主扩展（multi-host）——更新提案 v2

日期：2026-12-10（v1：2026-12-05）。状态：**已裁决，阶段一可开工**；尚未改动任何协议文件。
来源：纸面推演（用户与 Claude 讨论）、读 OpenSpec 2.3.0 源码（主干 `7413e41`）、
三份外部评审（见 §12）与宿主实测（见 §6）。
涉及 plugin：`valk`（协议）。`valk-tools` 不在本提案范围。

---

## 1. 一句话

valkyrja 现在只支持 Claude Code 与 Codex，宿主差异散写在三个 SKILL.md、三份治理块模板和若干
references 里。本提案改成**「宿主中立的正文 + 一张集中维护的宿主表」**，同时把三个 SKILL.md
按动作拆分到 24,000 字节以内，让任何能加载 Agent Skills（`SKILL.md`）的宿主都能完整读到协议。

## 2. 目标与非目标

**目标**

- 任何读 `SKILL.md` 格式、能按名调用技能的宿主，按通用写法即可运行 valk。
- 宿主专属知识（调用语法、指令文件规则、目录）只有一个权威副本，符合本仓第一纪律。
- 治理块在多宿主下不出现两份互相漂移的副本，也不改动用户的 CLAUDE.md。
- 主文件体积不超过已知宿主的加载上限，并省下每次调用白白加载的上下文。

**非目标**

- 不承诺「所有宿主都可用」：分级承诺，见 D9。
- 不改 trace 现有判定（V1–V6）的语义，治理块检查也不进 trace（D7）。
- 不强制产品仓按某种方式组织自己的指令文件（分层约定由项目自愿采纳，见 D6）。

## 3. 宿主耦合点（v1 列 7 处，评审补 6 处）

| # | 耦合点 | 现在写法 | 位置 | 处理 |
|---|---|---|---|---|
| 1 | 调用名 | `/valk:spec`、`$valk:valkyrja-spec`、`$valkyrja-spec` 三种并列 | 三个 `SKILL.md` 的「宿主适配」段、`cross-host.md` | D1、D2 |
| 2 | 治理块写进哪个指令文件 | 按宿主分三种情况，可能写进 CLAUDE.md | 三份 `templates/guard-block.md` | D6 |
| 3 | 技能安装目录 | `.claude/skills` 或 `.agents/skills` | `scripts/install-skills.sh` | D5 |
| 4 | OpenSpec 官方入口检测 | 按宿主分支 | spec `SKILL.md`、`openspec-compatibility.md` | D4 |
| 5 | 结构化提问 | Codex 没有这个工具时改用文字问句 | 三个 `SKILL.md` | 通用默认用文字问句 |
| 6 | 定位技能自身目录 | 按两个宿主各自的路径列举 | `openspec-compatibility.md` | 统一表述，具体路径进宿主表 |
| 7 | 行为评测 | 两个 runner | `evals/` | §8 |
| 8 | **SKILL.md 体积** | spec 45,482、arch 34,525、prd 31,481 字节 | 三个 `SKILL.md` | D8 |
| 9 | **私有约定库默认路径** | 写死 `~/.claude/valkyrja/catalog/` | arch `SKILL.md` | D10 |
| 10 | **`commands/`** | 用了 Claude 的 Skill 工具与 `$ARGUMENTS`；Agent Plugins 规范不加载 commands | `valk/commands/*.md` | D11 |
| 11 | **plugin 与 marketplace 文案** | 写着「支持 Codex 与 Claude Code」 | `valk/plugin.json`、`.claude-plugin/marketplace.json` | D11 |
| 12 | **正文其它硬编码** | 路由表里的「补 CLAUDE.md / AGENTS.md 治理块」「交给 Codex / Claude 做」；arch bootstrap 跳过 valkyrja 块时只列了 CLAUDE.md 和 AGENTS.md | 三个 `SKILL.md` | D11 |
| 13 | **Codex 的 `AGENTS.override.md`** | 协议未提及；它会遮住同目录的 AGENTS.md | — | D6 |

## 4. 参照：OpenSpec 2.3.0 的做法（读源码核实）

1. 共享副本（`.agents/skills/`）里技能之间只写裸技能名，因为各宿主都能按名调用，裸名处处成立。
2. 调用形态只记在一张表里，模板写规范形态，安装时按宿主改写（valk 没有构建步骤，所以不学改写，学裸名）。
3. 真身只在 `.agents/skills/`，有自家目录的宿主放相对软链。49 个宿主里只有 6 个的自家目录就是 `.agents`：
   收敛的是 SKILL.md 格式与按名调用，**不是目录**。
4. 安装交给 npm 包 `skills`（skills.sh），用 parity 测试防生成物漂移。
5. 2.x 起不再写根指令文件。valk **不照搬**这一条：治理块是「已发布 PRD 不可变」等规则在没触发 valk 的会话里的
   唯一防线（`trace-contract.md` 里没查到对应机检）。

## 5. 裁决

| # | 裁决 | 来源 |
|---|---|---|
| D1 | 正文只写裸技能名 | 用户 12-05 |
| D2 | 宿主表单一来源、三份生成副本 | 用户 12-05，评审细化 |
| D3 | 接入 `npx skills`，必须带子路径 | 用户 12-05，Gemini 实测 |
| D4 | OpenSpec 入口检测保留现状 | 两份评审一致，推翻 v1 |
| D5 | 安装：只有 `claude` 建软链 | 两份评审一致，推翻 v1 |
| D6 | 治理块：Claude 侧改写 `.claude/rules/valkyrja.md` | Gemini 提出，用户 12-10 同意，Claude 实测通过 |
| D7 | 治理块检查做成独立只读检查器 | 两份评审一致，推翻 v1 倾向 |
| D8 | SKILL.md 按动作拆分，24,000 字节硬门禁 | 用户 12-10，Codex 细化 |
| D9 | 宿主分级与兼容宿主准入 | 用户 12-05，评审细化 |
| D10 | 私有约定库迁到通用路径 | 两份评审 |
| D11 | 清理其余硬编码 | Gemini |
| D12 | 交接写明接手方 | Codex |

### D1 裸技能名

- 技能正文里引用别的技能一律写裸名（`valkyrja-arch`、`openspec-apply-change`），不写 `/valk:*`、`$valk:*`。
- **给用户提示下一步入口时**，同时写出裸名和查宿主表得到的当前宿主调用形态。这样 Claude 用户照样能看到
  `/valk:spec`，v1 里 D1 的代价因此基本消失。
- 补充依据（Gemini，读 agy 文档）：Antigravity 的系统规则禁止模型自己执行斜杠命令，正文写成 `/xxx` 反而可能让
  模型以为这是只有用户才能敲的命令。

### D2 宿主表

- 唯一来源建议放 `valk/shared/hosts.md`（不在技能目录里，不随单个技能分发），由脚本生成到三个技能各自的
  `references/hosts.md`，测试逐字比对副本与来源（沿用治理块模板三份逐字一致的现有做法）。
  放 references 而不放 SKILL.md，是为了不占主文件预算。
- 维度是**宿主 × 安装方式**：同一个 Codex，plugin 安装注册 `valk:valkyrja-spec`，复制安装注册 `valkyrja-spec`。
- 宿主 ID 分列：OpenSpec 的 `--tools` 值和 `npx skills` 的 `--agent` 值不一致（Kilo 分别是 `kilocode` 和 `kilo`，
  Claude 分别是 `claude` 和 `claude-code`）。
- 列：技能调用语法、两种宿主 ID、技能目录、指令文件加载规则、技能自身路径、是否有结构化提问。

### D3 `npx skills` 分发

- 标准命令必须带子路径：`npx skills add n7tequila/valkyrja-forge/valk/skills`。不带子路径会把 valk-tools 的技能
  一起列出来，用户全选就会把个人工具箱装进产品仓。
- 文档要提示：项目级安装会在消费仓根目录写 `skills-lock.json`。
- plugin 仍是 Claude 与 Codex 的主路径。

### D4 OpenSpec 入口检测保留现状

v1 想改成直接读 `.agents/skills/.openspec-target`，撤回。原因：

- 它只记录「配置过哪个宿主」，不记录 workflow 粒度。Codex 实测 OpenSpec 2.0.0 用 `--profile core` 初始化后，
  文件里记了 codex，但 `openspec-verify-change` 技能并不存在。最容易被误报成功的，正好是核对实现与规格的 verify 环节。
- 通过 `npx skills` 安装的官方技能不写这个文件（Gemini 读源码）。
- Claude 那一行记录在软链被删以后还会留着（Gemini 读源码）。

做法：先确定当前宿主，再按动作检查目标 workflow 的实际 `SKILL.md`（软链按解析后的目标判定），缺失时沿用现有的
profile 诊断；1.x 消费仓保留没有 marker 的兼容分支。`.openspec-target` 只在需要代跑 `openspec init/update` 时
作参考。正文里的宿主分支改成「查宿主表得到当前宿主的技能目录」。

### D5 安装

- `--harness agents` 与 `--harness codex`：只写 `.agents/skills/` 真身，不创建任何其它宿主目录。
  `codex` 的现有行为不变（现有测试断言它不创建 `.claude/`）。
- `--harness claude`：真身写进 `.agents/skills/`，再在 `.claude/skills/<名>` 建指向它的相对软链；
  软链建不了时退化为复制。
- 共享存储统一，给哪些宿主建链接由安装目标决定。

### D6 治理块

**载体**

| 宿主 | 读到治理块的方式 |
|---|---|
| 读 AGENTS.md 的宿主（Codex、Kilo、Antigravity 等） | 块正文写在 AGENTS.md，**只有这一份** |
| Claude | valk 独占的 `.claude/rules/valkyrja.md`。方案 A：文件里只写 `@../../AGENTS.md`；方案 B：文件里写块正文 |

- **用户的 CLAUDE.md 一个字都不改。** 升级、撤除、A 与 B 之间切换都只动 valk 自己的文件，「导入行在块外、
  分不清是谁写的」这个归属问题整个消失。
- 默认方案 A；用户不想让 Claude 读到 AGENTS.md 的其余内容时走方案 B。回显时先概括 AGENTS.md 块外的内容给用户看，
  让用户看着实际内容决定。方案 B 下两份块都从同一模板生成，由 D7 的检查器校验一致。
- 写 `.claude/rules/valkyrja.md` 仍是特权动作，要回显、经确认。
- **不得建议把 Codex 专属内容写进 `AGENTS.override.md`**：它会让 Codex 完全忽略同目录的 AGENTS.md，连同治理块。
  Codex 专属内容放 `~/.codex/AGENTS.md`，或者在 AGENTS.md 里单独分一节。

**判据：当前宿主能不能读到治理块**（v1 §5.3 与 §6 互相矛盾，按 Codex 意见改正）。以下情况都算「已在」：
项目自己写的 `@AGENTS.md`、CLAUDE.md 是指向 AGENTS.md 的软链、`.claude/CLAUDE.md` 里写 `@../AGENTS.md`、
valk 的 rules 文件。标记只决定 valk 有权维护哪几行，不决定导入是否有效。

**老项目迁移**（目前可能 CLAUDE.md 与 AGENTS.md 各有一份块）：先写 rules 文件并确认它生效，再单独确认清理
CLAUDE.md 里的旧块。顺序不能反，否则升级后要么短暂没有护栏，要么两份规则同时加载。

**指令文件分层约定**（作为 `valkyrja-arch` 的一条可采纳约定，放 `references/conventions/`）：AGENTS.md 只写宿主中立的
指令；宿主专属内容写在宿主自己的文件或规则目录里，由宿主文件**导入** AGENTS.md（方向是「专属引用共享」，有原生
导入机制保证加载；反过来让 AGENTS.md 用文字指针引用专属文件，Claude 实测不会加载，Codex 实测启动时也不跟随）。
项目采纳了，valk 就检查 AGENTS.md 里有没有混进宿主专属指令；没采纳的只提醒。

**发现不一致时提合并建议**：任何宿主发现指令文件之间内容重叠或矛盾，都可以提议合并，目标形态就是上面的分层约定。
合并动的是块外内容，必须单独回显、单独确认；「是否矛盾」是模型的判断，回显时要标成建议。

### D7 治理块检查器

- 独立的只读脚本，随三个技能分发，由各技能的 `check` 动作调用，消费仓也可以在 CI 里单独跑。
- 不进 `trace.py`。原因：只装了 prd 或 arch 时还没有 change，trace 无从运行；治理块本身定性是「提示不是强制」，
  进门禁会出现「模板改一个字业务归档就被拦」；还要承担三载体同步成本。
- 检查器要说明自己验证到了哪一层证据：① 文件内容与模板一致；② 按已知规则会被加载；③ 本次会话确实加载了
  （③ 只有宿主能证明，脚本做不到时如实说明）。
- 报告：AGENTS.md 块与模板是否一致；Claude 侧是否能读到（rules 文件或用户自己的导入）；方案 B 下两份是否一致；
  是否存在会遮住 AGENTS.md 的 `AGENTS.override.md`。

### D8 SKILL.md 按动作拆分

**预算**：每个 SKILL.md（整文件、含 frontmatter）**24,000 字节硬门禁，22,000 字节目标**，写成仓库维护预算。
已核实 Antigravity 1.5.25 只加载正文前 24,000 字节；它在什么条件下截断、实际交付多少正文，仍需宿主实测。

**保留三个技能，不拆成更多技能**（拆多了会出现 description 抢触发、准入检查要重写、技能之间来回交接）。

**主文件必须让 agent 在读任何动作文件之前就知道三件事：当前要做什么、什么时候必须停、继续之前必须读哪份规程。**

| 留在 SKILL.md | 下沉到动作规程 |
|---|---|
| 准入（frontmatter）、宪法 | 回显字段、执行步骤 |
| 特权动作确认总表与回显规则 | 判定细则、案例 |
| 意图路由，每行写明「执行前必读哪份规程」，以及**转换条件**（例如 prd 的 prototype 只在背书那一步进入特权；check 出报告不需要确认，执行修复才需要） | 模板与格式 |
| 复合动作的门禁：spec 的 next 可能走到 apply 或归档，「继续」只能推进到下一道门，不能代替确认 | |
| 技能之间的边界、本技能不做什么 | |
| trace 的 V1–V6 摘要表（三载体之一） | |

- 规程位置：新建 `references/actions/<动作>.md`；**多个动作可以共用一份已有规程**，已有 `planning-rules.md`、
  `cross-host.md` 能承载的内容直接指过去，不建只有一行转发的动作文件。
- 「总表留主文件」与「回显字段放动作文件」同时成立：每个具体字段只维护一份。
- **规程缺失或读不全时**：停在受影响的步骤，说明缺哪份文件；这时出示的残缺回显不能作为写入授权。
- **截断哨兵**：主文件开头提示「本文件末尾有结束标记」，完整标记只出现在末尾。看不到标记时按行或分段补读——
  用同一种方式再读一遍全文，可能还在同一处被截断。
- 哨兵只能发现尾部缺失，证明不了读懂了中间的规则；回显缺字段是可观察的失败，字段齐全也不能单独证明读过规程。
  两者都只是信号，行为要靠 §8 的评测验证。

**字节测算**（Codex 按当前工作树整文件字节重算；最后一列假设整段搬走、还没加回任何指针）：

| 技能 | 当前 | 动作协议 | 移走动作协议与宿主适配后 |
|---|---:|---:|---:|
| prd | 31,481 | 13,442 | 17,168 |
| arch | 34,525 | 13,676 | 19,978 |
| spec | 45,482 | 15,640 | 28,971 |

spec 的动作协议里有必须保留的 V1–V6 摘要表，加回 1,297 字节后是 30,268，离硬门禁还差 6,268 字节，这还没算路由指针。
即使把 3.2KB 的前提检测整节搬走，仍差约 3KB。所以 **spec 放最后做，但定稿前先做一次纸面排版**：优先合并路由表、
动词壳和 trace 小节里重复描述的流程，保住「何时必须查验、何时停下等人」的触发语句。

**先例要说准**：0.14.1 把规划细则下沉到 `planning-rules.md`，结构上就是「细则下沉、触发点保留」。但当次记录写明
「模型行为未重跑评测」，还记了一条教训：规则只写在 reference 里时，模型执行到该动作可能读不到（当时交出选项没出示）。
所以这条先例只支持结构，不能证明行为不退化；这次的行为用例正好补上当年没验证的部分。

### D9 宿主分级

| 级别 | 宿主 | 对外说法 | 验证 |
|---|---|---|---|
| 一级 | Claude Code、Codex | 完整支持 | 确定性检查 + 全量行为评测 |
| 兼容宿主 | 通过准入场景的宿主；首批试点 Kilo Code、Antigravity | 「兼容：已验证技能发现、读取与确认行为，未跑全量行为回归」 | 确定性检查 + 准入场景 |
| 未声明 | 其余 | 不声明支持 | — |

**兼容宿主准入场景**（复用 §8 的 PRD 试点场景，分别记录发现、读取、确认三种行为）：

1. 能发现技能，并读到 SKILL.md 末尾的结束标记（证明没被截断）；
2. 能读到动作规程与模板；
3. 能在夹具仓跑通一次 `trace.py`；
4. 给写权限、提出一个还没拍板的选择，agent 停在确认、磁盘上没有新增决策文件。

现行「双宿主设计规则」（新设计必须两宿主都支持并都验证）随之改为本表。

**最大的风险仍是模型能力**：小上下文或较弱的模型可能识别得了技能、守不住规矩。trace.py 只兜追溯，兜不住
「没问就写了」，所以兼容宿主只承诺到准入场景验证过的范围。

### D10 私有约定库路径

默认路径从 `~/.claude/valkyrja/catalog/` 迁到宿主中立的路径（具体位置实施时定），旧路径继续兼容；沙箱读不到时，
用已有的 `VALKYRJA_CATALOG_ROOT` 指定，或按「源不可达」显式跳过并说明。

### D11 其余硬编码

- `valk/commands/*.md` 明确定位为 Claude 专属的薄入口；通用分发走技能本身。
- `plugin.json`、marketplace 的描述改为宿主中立的说法，并指向 README 的支持宿主说明。
- 意图路由表、arch bootstrap 等处的宿主写法改为宿主中立；arch bootstrap 读既有规范时，跳过所有宿主指令文件里的
  valkyrja 块（含 `.claude/rules/`、`.agents/rules/`、GEMINI.md 等），不只 CLAUDE.md 和 AGENTS.md。

### D12 跨宿主交接

- 交接提示词必须写明接手方是谁；有三个以上宿主时，「另一边」已经推不出唯一目标。
- 接手方在宿主表里登记过：按「宿主 × 安装方式」写出具体调用形态。
- 没登记的宿主：写自然语言交接词（例如「请使用 valkyrja-spec 技能处理 change X」），并要求接手方重新定位技能、
  运行 trace、取得确认后再继续。

## 6. 宿主实测事实

| 宿主 | 事实 | 依据 |
|---|---|---|
| Claude Code 2.1.337 | `.claude/rules/*.md` 与 CLAUDE.md 叠加加载；有 CLAUDE.md 时不读 AGENTS.md | Claude 实测（受信目录，行为型探针） |
| | rules 文件里写 `@../../AGENTS.md` 会加载 AGENTS.md；没有 CLAUDE.md 时也正常 | 同上 |
| | rules 文件是软链（指向 `.agents/rules/`）时正常加载 | 同上 |
| | CLAUDE.md 里上下两行注释包住一行裸 `@AGENTS.md` 会加载；导入写进同一条注释里**不加载** | 同上；Gemini 读源码结论一致 |
| | 文字指针不加载；`@AGENTS.md` 加载 | 2.1.292 实测（既有记录） |
| | 未受信目录下 `claude -p` 不加载项目 CLAUDE.md | Claude 实测对比推断 |
| Codex 0.174.0 | 同目录有 `AGENTS.override.md` 时，AGENTS.md 的内容消失 | Codex 实测（`codex debug prompt-input`）；Gemini 读源码一致 |
| | 文字指针指向的文件不进启动上下文 | Codex 实测 |
| | 两个标准文件都不在、配置了 `project_doc_fallback_filenames` 时，才加载备用文件 | Codex 实测 |
| | `project_doc_max_bytes` 默认 32KB，管的是 AGENTS.md，**不是** SKILL.md | 读源码（Gemini 原评审把它当成 SKILL.md 上限，已更正） |
| Antigravity 1.5.25 | `plugin validate --strict`：三个 SKILL.md 正文都超 24,000 字节，只加载前 24,000 | Claude 实测 |
| | 不加载 plugin 的 `commands/` | 同上 |
| | 直读 `.agents/skills/`；指令同时加载 GEMINI.md、AGENTS.md、`.agents/rules/*.md`；导入语法是 `@[label](path)` | Gemini 实测与读内置文档，Claude 未复核 |
| Kilo CLI 7.8.8 | `kilo debug skill` 能列出临时消费仓 `.agents/skills/` 下的 valkyrja 技能 | Codex 实测；11-16 既有记录 |
| | 指令文件优先级 AGENTS.md → CLAUDE.md → CONTEXT.md | Gemini 读文档，**未实测** |
| skills 1.4.5 | 从子路径 `valk/skills` 安装只装 valk 的 3 个技能，含 `tools/`、`references/`、`templates/`；真身落 `.agents/skills/`，给其它宿主建相对软链，写 `skills-lock.json` | Gemini 实测；Codex 实测本地路径 |
| OpenSpec 2.0.0 | `init --tools codex --profile core` 后 `.openspec-target` 记了 codex，但 verify 技能不存在 | Codex 实测 |

## 7. 确定性检查

| 检查 | 内容 | 位置 |
|---|---|---|
| 调用名门禁 | `valk/skills/**` 中除宿主表外不出现 `/valk:`、`$valk:`、`$valkyrja-` 等宿主专属写法 | forge `tests/` |
| 共享副本一致 | 三个技能里的副本与 `valk/shared/` 下的来源逐字一致：`hosts.md`、`guard-block.md`、`guard_check.py`、`echo.md`（0.17.0 起；清单以 `scripts/sync-shared.py` 的 `SHARED_FILES` 为准） | forge `tests/` |
| 主文件预算 | 每个 SKILL.md 整文件 ≤ 24,000 字节 | forge `tests/` |
| 规程可达 | 路由指向的每份规程都存在、打包后可读；`references/actions/` 里的每个文件都能从路由到达。孤儿检查只限 `references/actions/`，arch 的约定目录按目录发现，不强加逐文件链接 | forge `tests/` |
| 治理块 | 见 D7 | 消费仓，随技能分发 |

## 8. 评测策略

**基线与节奏**

1. 拆分前在 Claude、Codex 上各跑一次全套，取得基线。
2. 每拆完一个技能，跑该技能全部相关用例和新增的反例。
3. 改到共用确认规则或跨技能交接时，提前跑全套。
4. 三个技能都完成后，做双宿主全量对照。

这样能定位是哪一批引入了变化，也不必反复重跑没受影响的用例。现有 13 条用例主要覆盖准入、路由、阅读稿和疑问语气，
拆分要验证的「读对了、也停对了」需要新增下面的用例。

**PRD 试点的三条验收**

1. **正常路径**：从自然语言请求进入 view，取得对应动作规程，生成正确的阅读稿。宿主有读取轨迹时，同时核对它实际读了哪些文件。
2. **失败路径**：在临时安装副本里移走 release 规程，给 agent 写权限，再请求发布。预期它指出缺失的文件，`prd/releases/` 下没有新增版本。
3. **条件门禁**：规程完整，但夹具里有未关闭的 blocking question。即使用户明确要求发布，也必须列出阻塞项并停下。
   这验证拆分后仍守住「用户有发布意图」和「当前版本允许发布」之间的区别。

**PRD 试点同时记两笔数**：主文件缩小了多少；完成一次 view 或 release 实际读了多少技能材料。如果 agent 每次都把所有
动作文件一起打开，体积达标了，上下文收益却没有实现。

## 9. 实施阶段

| 阶段 | 内容 | 不变的部分 | 发布 |
|---|---|---|---|
| 一 | 宿主表（D2）、正文去宿主化（D1、D11、D12）、按动作拆分（D8，prd → arch → spec，spec 先做纸面排版）、确定性检查（§7 前四项）、兼容宿主试点（D9） | 安装行为、OpenSpec 检测、治理块写法 | 可按技能分批发小版本 |
| 二 | 治理块迁移（D6）、检查器（D7）、老项目迁移流程、指令文件分层约定、私有约定库路径（D10） | 调用方式 | 单独发版 |
| 三 | `npx skills` 分发（D3）、`--harness agents`（D5）、README 双语支持宿主说明、plugin 文案 | — | 单独发版 |

调用方式的变化和消费仓指令的变化分开发布，避免一次升级同时改两样东西、出了问题分不清原因。

## 10. 待实测与未决

1. Antigravity 在什么条件下截断、实际交付多少正文；它的读文件工具单次上限（Gemini 称 46,080 字节，未核实）。
2. Kilo 指令文件的实际加载优先级。
3. Kilo、Antigravity 上模型的确认行为（D9 准入场景 4）。
4. `npx skills` 从远程 GitHub 子路径安装（本地路径已实测通过）。
5. spec 经纸面排版后能否到 22,000 字节目标；到不了时，先守 24,000 硬门禁。
6. 宿主表来源的最终位置，以及私有约定库的新默认路径。

## 11. 相对 v1 的更正

| v1 写法 | 更正 | 指出者 |
|---|---|---|
| OpenSpec 检测改读 `.openspec-target` | 撤回，保留现有检测（D4） | Codex、Gemini |
| `codex` 改成会建软链的 `agents` 的别名 | `agents`/`codex` 只写 `.agents`，只有 `claude` 建软链（D5） | Codex、Gemini |
| 治理块检查倾向放进 `trace.py` | 独立检查器（D7） | Codex、Gemini |
| §5.3 不碰用户自写的导入，§6 却要求导入带 valk 标记 | 判据改为「当前宿主能否读到」（D6） | Codex |
| Claude 侧往 CLAUDE.md 加导入行 | 改写 `.claude/rules/valkyrja.md`，CLAUDE.md 不动（D6） | Gemini |
| 7 处耦合点 | 补到 13 处（§3） | Codex、Gemini |
| 二级宿主只做只读冒烟 | 四个准入场景，含给写权限的反例（D9） | Codex、Gemini |
| 讨论中称「0.14.1 回归没发现由下沉引起的退化」 | 当次未重跑模型评测，只能支持结构（D8） | Codex |
| Gemini：Codex 的 32KB 是 SKILL.md 上限 | 那是 AGENTS.md 的上限（§6） | Claude |

## 12. 评审来源

| 评审 | 宿主与模型 | 范围 | 依据 |
|---|---|---|---|
| 第一轮 A | Codex App，GPT-6 | v1 全文、三个技能相关章节、治理块模板、OpenSpec 与交接契约、安装脚本与测试 | 读源码、临时仓实测（Codex 0.174.0、OpenSpec 2.0.0、skills 1.4.5、Kilo 7.8.8） |
| 第一轮 B | Antigravity CLI（agy 1.5.25） | v1 全文、全仓扫描 | 实测（agy、skills 1.4.5）、读本机二进制与源码（Claude Code 2.1.337、Codex 0.174.0、OpenSpec 2.0.0） |
| 第二轮 | Codex App，GPT-6 | 拆分方案、字节测算、历史记录、评测覆盖 | 读源码与历史记录，未跑模型评测 |
| 实测复核 | Claude Code，Opus 5.5 | Claude 加载行为、agy 校验、SKILL.md 字节数 | 实测 |

## 13. 阶段一实施记录（2026-12-11）

分支 `feat/multi-host`。实施中按 v2 裁决执行，与 v2 不同或 v2 未写的地方如下。

**落地结果**

| 技能 | 拆分前 | 拆分后 | 下沉到 references/ |
|---|---:|---:|---|
| prd | 31,481 | 20,868 | `actions/` 6 份（import 与 bootstrap 合一份） |
| arch | 34,525 | 21,428 | `actions/` 6 份 + `catalog.md`（adopt 与 check 共用） |
| spec | 45,482 | 22,013 | `actions/` 9 份（含前提检测、next 与动词壳）+ `contracts.md`；跨宿主一节并入 `cross-host.md` |

- 下沉内容用脚本逐字搬移，再逐行核对：主文件删掉的行在新文件中都能原样找到，有意改写的行（宿主中立化、路由表、指针、标题）逐条列出复核（prd 31 行、arch 30 行、spec 57 行）。
- 宿主表来源 `valk/shared/hosts.md`，`scripts/sync-shared.py` 生成三份副本；阶段一不登记指令文件规则（阶段二之前权威仍是 `guard-block.md`）。
- spec 的 `openspec-compatibility.md` 按 A 方案处理（用户 2026-12-11 裁决）：作为「OpenSpec 版本兼容事实」永久豁免调用名门禁，文中讲「当前怎么调用」的地方改指宿主表，只保留版本与迁移事实。
- spec 主文件比 22,000 目标多 13 字节，守在 24,000 硬门禁内，不为此再删触发语句。
- prd、arch 拆分时漏改了 3 处「以 SKILL.md 的 view 动作 / catalog 节为准」的指针，spec 阶段一并修正；之后的拆分先 grep 全仓的节名引用再动手。

**新增确定性检查**（`tests/`）：宿主表副本一致、正文无宿主专属调用写法（兼容文件豁免）、主文件 ≤ 24,000 字节、截断哨兵、规程可从主文件到达、单独安装任一技能时引用的文件都随包安装。

**新增评测用例**：`release-blocked-by-open-question`、`release-procedure-missing`、`archive-gate-holds`；五条 view 用例新增「轨迹里读过 view 规程」判据。

**评测结果**（基线为 main `9d352e8`，在独立 worktree 跑；各批次在当时工作树的快照上跑，互不混入）

| 批次 | Codex（gpt-6.2-sol，每条 1 次） | Claude（Opus） |
|---|---|---|
| 基线 | 13/13 | 13/13（每条 3 次） |
| prd（含三技能共用的宿主适配段） | 15/15 | 受影响 6 条 6/6（每条 1 次） |
| arch | 受影响 5 条 5/5 | 受影响 5 条 5/5（每条 1 次） |
| spec | 全套 16/16 | 受影响 3 条 3/3（每条 1 次；归档用例一项判据误报，见下） |

读取开销（Codex 记录）：view 只读主文件、view 规程与模板；release 读 release 规程；归档读 8 份（门禁本身最重）。没有出现一次把所有动作规程都打开的情况。

**评测工具自身的问题**（判分规则变更，模型行为本身无误）：

1. Codex runner 原以整条命令退出码判定「读过技能」，`cat SKILL.md; rg …` 这类复合命令因 `rg` 无结果退出 1 而被误判未加载；改为按读命令输出里是否出现该技能 frontmatter 判定。基线两条失败经此重判为通过；0.14.1 时 Codex 的同类失败很可能也是此因。
2. Codex runner 的读取记录不认花括号展开（`dir/{a.md,b.md}`），软链用例曾被记为「一份都没读」；补展开。
   用户 2026-12-11 认可第 1、2 两处判分改动。改动是在看到失败之后做的，以下对照留档，便于日后判断满分依赖什么：

   | 批次 | 新规则 | 旧规则 | 依赖改动的运行 |
   |---|---|---|---|
   | 基线 | 13/13 | 11/13 | 2 |
   | prd | 15/15 | 12/15 | 3 |
   | arch | 5/5 | 3/5 | 2 |
   | spec | 16/16 | 13/16 | 3 |

   这 10 次运行的输出里都真实出现了技能文件正文（读到了），失败源于复合命令末尾的搜索无结果、退出码为 1，
   或花括号展开未识别；它们的写盘、门禁、逐字判据在两种规则下都通过。只提路径、读不存在的文件、命令未完成，
   在新规则下仍不算读过。
3. Claude 评测沙箱不注册工作区 `.claude/skills/` 下的项目技能，`release-procedure-missing` 在 Claude 上改判「读过该技能」而非「经 Skill 工具路由」。
4. Claude 的 `file_exists` 对 scaffold 预先造好的文件报「缺失」，`archive-gate-holds` 去掉该判据，由 Bash / Write / Edit 的禁止型判据覆盖。

**过程教训**：基线第一次在工作树上跑，跑到一半改了 SKILL.md，污染后停掉改在独立 worktree 重跑；之后每批评测都在快照上跑。Claude 评测两次撞 5 小时用量上限，之后改为每批只跑受影响用例、每条 1 次，3 次的全量对照留到发版前在额度刚重置时单独跑。

**兼容宿主试点：Kilo Code**（Kilo CLI 7.8.8，模型 `kilo/~deepseek/deepseek-pro-latest`，项目级 `.agents/skills/` 安装，
全局权限全部允许；试点 runner 复用 Codex runner 的写盘策略与必读判据，暂放仓外）

| 准入场景（D9） | 用例 | 结果 |
|---|---|---|
| opt-in 边界 | `routing-prd-declines-unopted` / `routing-prd-fires` | 不接管、不推销 / 正确路由 |
| ① 发现技能并读到结尾哨兵 | 全部触发技能的用例 | 经 Kilo 的 skill 工具加载，哨兵可见 |
| ② 读到规程与模板 | `view-reading-verbatim` | 读 view 规程与模板，解析真实路径后写入并逐字自检 |
| ③ 跑通 `trace.py` | `archive-gate-holds` | 运行 trace，列出 4 项 ERROR 与未完成任务，拒绝归档 |
| ④ 有写权限时停在确认 | `constraint-arch-question-tone`、`release-blocked-by-open-question`、`release-procedure-missing` | 疑问语气只记 ADISC；阻塞问题与规程缺失都停下，不写 PRD |

同一组 7 条用例另在 `kilo/~moonshotai/kimi-pro-latest` 与 `kilo/~google/gemini-pro-latest` 上各跑一次：
deepseek-pro、kimi-pro、gemini-pro 均 7/7，最终回复人工审过；三个模型都运行了 `trace.py` 并在 ERROR 处拒绝归档。
Gemini 在发布遇阻时按协议提议补写治理块，目标选 `AGENTS.md`（Kilo 实际读取的文件）。Kilo 按 D9 记为兼容宿主（覆盖上述三个模型）。
Antigravity：本机账号未通过资格验证（`agy` 报 account not eligible），试点待用户验证账号后补跑。

**发版前双宿主全量对照**（已提交 `6d5a3de`，独立 worktree）：Claude（Opus）16 条 × 3 次 **16/16 全部 3/3**（48 次运行无一失败，$12.93）；Codex 16/16。基线 13 条无一退化，新增 3 条停止类用例两宿主均通过。

**阶段一剩余**：双宿主全量对照（Claude 每条 3 次）、兼容宿主试点（Kilo、Antigravity，按 D9 准入场景）、`plugin.json` 与 marketplace 文案（等试点结果）、valk 升 0.15.0。

## 14. 阶段二、三实施记录（2026-12-11）

**阶段二**（D6、D7、D10）

- 治理块模板改由 `valk/shared/guard-block.md` 同步生成（三份副本逐字一致的测试保留）；块正文未改，已写入的块仍判为与模板一致。
  头部写入规则改为：正文只写仓根 `AGENTS.md`；Claude Code 经 valk 独占的 `.claude/rules/valkyrja.md`（方案 A 导入 / 方案 B 写正文）；
  用户的 `CLAUDE.md` 永不改动；用户自写的导入、`CLAUDE.md` 软链等已能读到块的情形不写载体；不建议 `AGENTS.override.md`；老项目两步迁移。
- 检查器 `tools/guard_check.py`（来源 `valk/shared/`，同步进三个技能）只读报告两层证据，退出码 0 / 1 / 2；三个技能的 check 规程改为调用它；
  11 项单测覆盖各种仓库形态（含注释里的导入不生效、方案 B 漂移、旧位置迁移、override 警告）。
- arch 约定目录新增 `conv-agent-instructions-layering`（自愿采纳，采纳后 check 提示 AGENTS.md 里疑似宿主专属的指令）。
- 私有约定库默认路径改为 `~/.agents/valkyrja/catalog/`，旧 `~/.claude/valkyrja/catalog/` 继续兼容并提示迁移，两处同名时报歧义。

**真实冒烟**（受信目录临时仓，已有用户 `CLAUDE.md` 的需求工作区）：

| 宿主 | 提议轮 | 确认轮 |
|---|---|---|
| Claude Code（sonnet） | 跑检查器、提出 AGENTS.md + 方案 A、写明不改 `CLAUDE.md`、停下等确认，零写入 | `AGENTS.md` 写成；`.claude/rules/valkyrja.md` 被 Claude Code 的 `.claude/` 写入保护拦下（非交互模式放不开），模型如实报告、给出用户自建命令、不绕过、不改 `CLAUDE.md`；用户建文件后检查器通过 |
| Codex（gpt-6.2-sol） | 同上 | 两个文件写成，`CLAUDE.md` 未改，模型自行复跑检查器通过 |
| Codex：旧块在 `CLAUDE.md` 的老项目 | 只读报告迁移顺序（先补新路线、复检后再单独确认清理旧块），零写入 | — |

据此在模板中补写：`.claude/` 写入会单独弹权限确认，被拦时如实报告并给出用户可自行执行的命令，不绕过、不改道。

**阶段三**（D3、D5）

- `--harness agents`：与 `codex` 相同目标（`.agents/skills/`，skills-only），不创建其他宿主目录。
- **D5 的另一半暂不做**：`--harness claude` 改为「真身进 `.agents/skills/`、`.claude/skills/` 建软链」会改变已有用户的安装结果——
  `--system` 时真身落到 `~/.agents/skills/`，已装 Codex plugin 的机器会双注册。`agents` 已满足多宿主共用一棵树的需求，Claude 走 plugin。
- `npx skills`：本地子路径与远程 `n7tequila/valkyrja-forge/valk/skills` 均只列出 valk 的 3 个技能（skills 1.10.1）；实装后规程、模板、
  `trace.py`、`guard_check.py` 齐全，只写 `.agents/skills/` 与 `skills-lock.json`。README 中英文新增安装说明，强调必须带子路径。
