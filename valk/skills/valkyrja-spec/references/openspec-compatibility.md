# OpenSpec 兼容性与官方 skill 冲突缓释（详版）

> **何时读本文件**：会话启动的前提检测发现缺 workflow 或宿主入口来源不明、准备归档、
> 写 `openspec/config.yaml` 注入、宿主没给出技能路径而要定位 trace.py、
> 或遇到官方 skill 行为与本技能门禁冲突时。
> 检测入口见 [workflow.md](workflow.md)「前提检测」，执行清单见 [preflight.md](actions/preflight.md)。
>
> 以下行为均为对 OpenSpec **v1.9.0 实测确认**，非文档推断；
> 标注 (1.10.0) 的条目在 v1.10.0 上补测，标注 (2.0.0) 的在 v2.0.0 上实测（2026-11-13）。
> trace.py 的 V1.1 以 **[1.9.0, 2.4.1] 为已实测验证区间**：保留 1.9.0 下界；
> 2.4.1 于 2026-12-25 在隔离消费仓复验，1.9.0 / 2.0.0 / 2.4.0 同组回归通过（保留旧版损坏 YAML 的已知差异）。
> 2.1–2.3 未逐版安装，不代表每个中间版本均已实测；
> 1.11–1.17 未逐版安装，按官方发布说明逐条核对过与第六节相关的改动。
> 高于区间只 WARNING 不拦，但升级后应回到本文件逐条复验第六节的依赖行为再抬区间上界。
> npm 安装自 1.16 起要求 Node ≥ 22.12；不满足时用官方独立安装包。
>
> **Codex 适配依据（2026-10-06）**：宿主目录、skills-only 与调用名来自
> [OpenSpec 官方支持工具表](https://github.com/Fission-AI/OpenSpec/blob/main/docs/supported-tools.md)
> 与本机 v1.10.0 CLI/安装源码核对；workflow 名与 profile 来自
> [官方命令说明](https://github.com/Fission-AI/OpenSpec/blob/main/docs/commands.md)。
> 这些是安装契约依据，不等于 Codex 模型行为已完成真实项目端到端验证。

## 一、环境前提的条件分支

### `openspec init` 的副作用

(2.4.1) **默认改为全局技能安装**，不再保证项目目录内有官方技能。
本仓复验采用 `openspec init --scope project --tools <宿主 ID>`，显式保持项目级安装；
该选择写入 `openspec/config.yaml` 的 `skillsScope: project`，后续 `openspec update` 保留它。
2.4.0 接受同一参数但 init 不保存该选择，更新前重新核对作用域。
旧 CLI 不支持 `--scope` 时沿用原命令，不传此参数；先以 `openspec init --help` 核对。
用户已有全局安装时，按宿主给出的实际加载路径或 `references/hosts.md` 第二节的全局路径
检查完整 SKILL.md；项目缺副本不等于缺 workflow。两处都有且加载来源不明时先报告歧义。
**代跑 init/update 前先查写入范围。** `--scope project` 只限定技能安装位置。
即使技能装在项目内，已有 workflow 且全局未显式设置 profile 时，2.4.1 扩展安装或
首次更新仍可能推断并保存全局 profile，提示「已是最新」也可能写入。另查旧版宿主产物，
尤其是 Codex 用户目录下的 `prompts/opsx-*.md`，1.9.0 可能删除同名自定义提示。

- 只读查实际配置路径、显式设置、已装宿主和旧文件。支持时先跑 `openspec update --dry-run --json`，
  检查配置写入、技能增删、迁移、待选择项及失败。预演仅覆盖对应的 update，不代替 init 检查。
- 无预演时按当前 CLI 的迁移规则核对已有文件。无法确定写入或删除边界时不代跑。
  回显字段见 `references/actions/preflight.md`。执行时如出现范围外迁移或切换安装位置的提示，停下核对。
2.4.1 全局安装只核对了默认行为与安装源码，未做全局更新或模型委托端到端测试。
版本依据：[官方 v2.4.1 发布说明](https://github.com/Fission-AI/OpenSpec/releases/tag/v2.4.1)。

宿主由当前会话或用户显式指定，不由仓库里的目录推断。

(2.0.0) **所有宿主共用 `.agents/skills/openspec-*/SKILL.md` 一份正文**，按当前 profile 生成；
Claude 用 `openspec init --tools claude`，在 `.claude/skills/openspec-*` 放**指向
`.agents/skills/` 的目录软链**（实测 Claude Code 经软链正常加载）；
Codex 用 `openspec init --tools codex`，直接读 `.agents/skills/`。各宿主当前的调用形态见 `references/hosts.md` 第一节。
`/opsx:*` 命令已删除，`delivery` 设置不再需要；`openspec update` 会清理旧版生成且未被
编辑的命令与重复技能（编辑过的保留并列出）。同仓两宿主可一次 `--tools claude,codex`，
`.agents/skills/.openspec-target` 逐行记宿主（Claude 一行为 `claude own-files`）。

1.x 旧项目：Claude 在 `.claude/` 下生成独立 skills 与 `/opsx:*` 命令（受 delivery 影响），
Codex 为 skills-only；遇到时建议升级 CLI 后在项目内跑 `openspec update`（先查上述影响并确认）。
**数量随 profile 而变，不要向用户断言固定数量**。

root 已存在而当前宿主未配置时，以对应 init 补配置；另一个宿主的产物不算本宿主可用。
旧 Codex `.codex/skills/` 交给官方 init/update 协调：官方只在替代品写入后清理可识别的
受管旧技能；不要把这条当成全局旧提示词的保留保证，不手工扫掉整个目录。
`.agents/skills/` 可能由 `agents` 或其他宿主维护，仅有目录不代表已按 Codex 配置；
有 `.agents/skills/.openspec-target` 时读取宿主标识，旧无标识产物读生成的调用语法
（`$openspec-*` 为 Codex，只有 `/openspec-*` 则为通用宿主）。
需要转为 Codex 时先回显影响，再显式 `openspec init --tools codex`（支持作用域参数时按上文追加 `--scope project`）。

### 缺 workflow 时的补救：先判 profile，再决定手段

先用 `openspec config list` 确认有效 profile、来源和 workflow（以当前 CLI 支持的只读命令为准）。
默认 core 可没有显式 workflows 字段，`openspec config get workflows` 因此可能退出 1。
core 按当前版本内置集合判断；custom 核对显式选择及隐式依赖（2.4.1 的 archive 会带上 sync）。
如预演显示将迁移 profile，同时核对迁移后的集合。无法判定或配置损坏时先报告，不能猜测或改写。

- 已启用但缺入口：未配置当前宿主时补 init，已配置时按实际作用域更新。
- 未启用：直接 update 不会补齐目标，还可能清理被排除的技能。先提议通过
  `openspec config profile` 选择包含目标的工作流，说明会影响其他项目。选择后重新核对更新计划，若提示立即应用且尚未确认更新，选 No。
- 上述写入按 `references/actions/preflight.md` 回显并经确认，禁止顺带改 profile。

检测以当前宿主实际加载路径下完整 `SKILL.md` 为准（项目/全局按上文判定，软链解析后检查）；
项目级路径为 Claude `.claude/skills/`、Codex `.agents/skills/`。仅 1.x 旧项目可能出现 Claude delivery=commands 而技能未生成：
此时可用已存在的 `/opsx:*` 命令委托，或建议升级 CLI 后 `openspec update`；2.0 起无此分支。propose/apply/verify 委托前分别检测实际入口，
调用形态按当前宿主查 `references/hosts.md` 第一节；不要把 Claude 的 `/openspec-apply-change`（1.x 为 `/opsx:apply`）写成不存在的 `$openspec-apply`。

若同时提示 CLI 有新版本，先建议升级 CLI 再 `openspec update`——新版本可能带来新 workflow。

### sync 与 verify 的严重性不同

| workflow | 缺失后果 | 是否有替代 |
|---|---|---|
| `openspec-sync-specs` | valk 不委托官方 archive skill，2.4.1 官方能力见下 | **有**——归档改走 CLI（见下） |
| `openspec-verify-change` | 状态机中「实现代码 ↔ change artifacts」一环缺失 | **无** |

**verify 不在官方 `core` profile 内**（core ＝ propose / explore / apply / update /
sync / archive），因此一个刚 `openspec init` 的标准项目**大概率没有它**。

> **verify 缺失比 sync 缺失严重**：本技能的 trace 只管 PRD ↔ spec，
> 不做「代码 ↔ artifacts」这件事，缺了它就没有任何替代方案，闭环会缺一段。
> 缺失时必须显式告知用户这一后果，而不是一句「可补装」带过。

### 本地目标与 store

2.4.1 的显式 `--store` 可选中另一份同名 change，项目指针和全局 `defaultStore` 也可能改变选根。
valk 支持范围见 `references/trace-contract.md` V1.2。1.9.0 的 Apply 任务未提供 `sourcePath`，
仍可通过 `status.changeRoot` 和 Apply 的 `changeDir` 核对目标。

### 宿主没给出技能路径时定位 trace.py

按 `references/hosts.md` 第三节定位本技能目录，再用其中的 `tools/trace.py`。
找到多份且无法确认哪份与当前加载的技能同版时报告歧义，不挑一份用；一份都没有时报工具故障。
两种情况都不得冒称 trace 已通过。

## 二、归档路径的选择

trace（pre-archive）放行后，**优先委托 CLI**：`openspec archive <change-name>`
（回显后经人确认执行），随后跑 V6。

理由：CLI 自带 validate → 合并 delta → 必要时 capability 退休 → 移动 change
→ 失败时回滚的完整实现，**不依赖 `openspec-sync-specs` skill 是否安装**；
且官方 archive *skill* 的设计原则是「警告不阻塞」，与本技能的门禁语义相悖。

**2.4.1 官方能力。** 实测生成的 `openspec-archive-change/SKILL.md` 允许在选择同步但缺少独立
`openspec-sync-specs` 时，由代理在归档流程内合并 delta 并校验主规格。

**valk 的委托限制。** 用户指定官方 archive skill 时仍须先确认当前宿主已安装且能读取独立 sync workflow，
并按 `references/actions/archive.md` 核对委托前提。缺失时不代做内联合并，说明限制并提议 CLI 路径，按原门禁确认。

## 三、config.yaml 注入：抑制 propose 重新追问已决事项

baseline 首次定稿时（经确认）写入 `openspec/config.yaml` 的 `context` 与 `rules`
（模板见 `../templates/config-injection.yaml`）。

**config 只写与具体 PRD 无关的通用治理协议**——绝不写死某个 PRD 或基线路径，
否则多 DOMAIN 仓库中后写的绑定会覆盖先写的，造成**串域**（具体绑定见 references/contracts.md 契约一，
在 proposal.md 的 Requirement Authority 块）。因此该注入通常**只需写一次**，
后续 initiative 复用同一份协议。

### 写入后必须实跑验证（静默失效的坑）

```
openspec instructions specs --change <任一change> --json
```

确认 `context` 与 `rules` 确已出现在返回中。

**config.yaml 解析失败时 CLI 只打一行 warning 便静默忽略整个文件**——
注入全部失效而表面无异常。已踩过的具体坑：多行 rule 条目未用 `|-` 块标量书写时，
正文中的冒号会被 YAML 误判为隐式键，整份配置报废。

### 效力边界（必须向用户说明）

这是 **prompt 级建议，不是强制**——官方 skill 明确规定 `context`/`rules`
与内置指令冲突时以内置指令为准。注入只降低摩擦，**真正的保证来自 trace 的机检**。

## 四、官方 skill 的三个冲突面

### explore 侧门

官方 explore skill 可不经本技能直接 `openspec new change`。
这是合法的探索出口，本技能不禁止，但 `status` 与 `trace` 必须把磁盘上存在却不在
基线计划中的 change 列为**计划外 change**，要求人裁决：纳入基线（补记裁决）/
保持探索态（不得归档）/ 删除。**计划外 change 一律不得通过归档门禁**——
唯一出口是 decompose 纳入计划；「保持探索态」的裁决可在基线例外记录做**备案**
（行含 change 名与「计划外」），备案只消 trace 对它的重复提醒，不改变不得归档。

### `skip_specs` 逃生口

`.openspec.yaml` 的 `skip_specs: true` 会让 `openspec validate` 接受零 delta 的 change。
本技能视其为**需人工裁决的例外**：trace 一律 ERROR，除非基线「例外记录」中已有
对该 change 的显式裁决与理由。
理由：零 delta 意味着该 change 不携带任何可追溯需求，会在覆盖对账中制造静默缺口。

### 已知治理缺口（诚实写明）

若用户直接调用官方 `openspec-apply-change`、`openspec-archive-change` 技能（任一宿主、任一调用形态，
含 1.x 的 `/opsx:*` 命令）或 `openspec archive`，
本技能**无法拦截**——官方 archive skill 的原则是「警告不阻塞」，
且它不会执行本技能的门禁。本技能只能保证：**经由本技能执行的 apply 与归档，
一定先跑过 trace**。绕过路径只能靠约定与未来的 CI 兜底。

**不得在任何场合承诺本技能能拦截绕过路径，也不得声称能事后证明某次归档曾放行过**
（trace 只读、不写 receipt，事后没有状态证据）。

## 五、validate 前移（纯增益、零冲突）

官方 skill 从不调用 `openspec validate`，delta 正确性直到归档阶段才由合并逻辑检查。
本技能在 trace 的 V5.1 中显式调用，把校验前移到 apply 之前。

## 六、已实测确认的其他行为

- `Sources:` 行不触发 `openspec validate --strict` 任何 issue
- `openspec archive` 合并时会随 ADDED / MODIFIED 把 `Sources:` 一并带进主 spec
- 在 `openspec show <spec> --type spec --json` 中 `Sources:` 呈现为
  `requirements[].text` 的首行，可直接机读提取
- proposal.md 增加自定义 `## Requirement Authority` 节不影响 `validate --strict`
- `openspec list --changes --json` 返回 `{"changes":[...], "root":{...}}`——
  解析时须取 `changes` 键，直接迭代顶层会把 `"changes"`/`"root"` 当成 change 名
- `rules` 注入验证必须使用带 `--change` 的 instructions 输出；历史记录中不带该参数
  曾静默不含 rules，本轮 1.9.0 / 2.0.0 / 2.4.1 在已有 change 时均直接退出 1，提示缺少 `--change`。
  **无 change 的仓里验证注入必须先
  `openspec new change` 造一次性探针 change**，验证后删除其目录，
  否则「探针为空」与「注入失效」不可区分（零对象 ≠ 零发现）
- (2.0.0) 以上各条与下面的嵌套 capability 在 2.0.0 上复验通过；另实测：
  delta 中的 `## Purpose` 只在**新建** capability 时带进主 spec，未写则归档留下占位
  Purpose，主 spec 的 `validate --strict` 会因占位失败（所以模板要求新 capability 写 Purpose）；
  1.16 起 `config.yaml` 无法解析时 `validate` 退出 1（V5 因此能暴露），但 `instructions`
  仍只警告并忽略，注入后的实跑验证仍须保留
- (2.0.0) **tasks.md 末尾追加的任务组被识别**：`openspec instructions apply --json`
  列出追加组里的未勾选项（带行号），状态从 `all_done` 回到 `ready`；不带复选框的说明文字
  不计入进度，`validate --strict` 照常通过——cross-host.md 复审组格式依赖这一点
- (2.0.0) 官方 spec-driven schema 指引在 tasks.md 末尾可选 `## Workflow follow-up` 节，以普通列表
  记录归档等需在归档时/之后做的步骤，不计入任务进度；本技能追加的复审组排在其后，不与之冲突
- (1.10.0) **嵌套 capability 是一等语义**：delta 放
  `specs/payments/refunds/spec.md` 时 `validate --strict` 通过，`archive` 输出
  「Applying changes to openspec/specs/payments/refunds/spec.md」——
  capability 身份是 specs/ 下**完整相对路径**，归档合并保持嵌套、不压平。
  trace 的主 spec 反查必须同口径（trace-contract.md「capability 身份」节）

- (2.4.1) `tests/test_openspec_compatibility.py` 复验：Claude/Codex 项目级 init/update、
  Sources 的严格校验与 ADDED/MODIFIED 归档保留、嵌套 capability、Purpose 保留及主 spec 严格校验、
  自定义 Authority、list JSON、配置注入及损坏 YAML、追加复审任务与普通 follow-up 列表。
  另验证 2.4.1 默认 profile、更新预演及实际迁移、创建、实施和归档的生命周期指令及实施配置错误的返回值。
  `tests/test_openspec_codex.py` 复验安装后的 trace 与 status；上述均为真实 CLI，非模型行为评测。
