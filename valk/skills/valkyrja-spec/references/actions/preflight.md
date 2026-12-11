# 前提检测（会话启动仪式）

> **何时读本文件**：每次会话首次进入本技能时读，按顺序做完检测再复述状态。
> 本文件是 valkyrja-spec 的动作规程，只写「怎么做」；触发条件、确认门槛与宪法以 SKILL.md 为准。
> 文中路径均相对技能根目录（`templates/…` 即技能目录下的 templates/）。

每次会话首次进入本技能时，按顺序检测并把结果并入状态复述：

0. **当前宿主**：按宿主适配节确定，随后只检测该宿主的官方入口：当前宿主的项目技能目录
   （查 `references/hosts.md` 第二节）下的 `openspec-*/SKILL.md`，文件须存在且可读；软链按解析后
   可读判定（OpenSpec 2.0 起 Claude 侧是指向 `.agents/skills/` 的软链）。
   另一个宿主的安装不能代替本宿主；只装了命令、缺宿主标识或来源不明时，
   按 openspec-compatibility.md 第一节判定。
1. **CLI 可用性**：`openspec --version` ≥ 1.9.0（高于已实测区间上界——当前 2.0——
   时不拦，但提示核对 openspec-compatibility.md 第六节后再抬区间）。缺失则给出
   `npm install -g @fission-ai/openspec` 并停止——本技能的全部动作都依赖它。
2. **`openspec/` 根**：`openspec context --json` 是否返回有效 root。
   缺失则**回显将执行的命令与将生成的文件清单，经人确认后**代跑
   `openspec init --tools <当前宿主的 OpenSpec ID>`（查 `references/hosts.md` 第二节）；
   root 已存在但当前宿主未配置时同样经确认补跑。两个宿主生成的东西不同、
   数量随 profile 而变，不向用户断言固定数量（见 openspec-compatibility.md 第一节）。
3. **官方 sync workflow**：当前宿主 skill 根下 `openspec-sync-specs/SKILL.md` 是否可读。
   缺失**不阻塞**——归档走 CLI 有确定性替代（见「归档路径的选择」）。
4. **官方 verify workflow**：当前宿主 skill 根下 `openspec-verify-change/SKILL.md` 是否可读。
   **verify 不在官方 `core` profile 内**，刚 init 的项目大概率没有。
   **缺失比 sync 严重**：本技能的 trace 只管 PRD ↔ spec，不做「代码 ↔ artifacts」，
   缺了它闭环少一段且**无任何替代**——必须显式告知后果，不可一句「可补装」带过。

   > 3、4 两项的补救**取决于 profile，必须先 `openspec config get workflows` 判断**
   > 是「产物过期」还是「profile 未启用」——手段完全不同，且后者要改全局配置
   > （特权动作）。完整条件分支见
   > [references/openspec-compatibility.md](references/openspec-compatibility.md)。

   propose / apply 委托前也分别检查 `openspec-propose/SKILL.md` 与
   `openspec-apply-change/SKILL.md`，缺失时走同一补救分支，不凭空声称已调用官方技能。
   委托时按当前宿主的调用形态（`references/hosts.md` 第一节）调用 `openspec-propose`、
   `openspec-apply-change`、`openspec-verify-change`、`openspec-sync-specs`；归档仍优先 CLI。

5. **基线**：`docs/product/baselines/` 下该 DOMAIN 的最新基线是否存在且 `status: active`。

然后读取基线、基线 `prd_release` 指向的 release（只读机读区与 Open Questions）、
`openspec list --changes --json` 并逐个 `openspec status --change <name> --json`（现算），
用 3–5 句复述：基线版本、纳入/延期/非软件/外部/冲突分布、planned change 进度、
计划外 change、阻塞项。

## 确认回显必须包含

| 特权动作 | 回显必须包含 |
|---|---|
| 代跑 `openspec init` | 当前宿主与完整命令行；将创建的文件清单；是否覆盖当前宿主技能目录里的既有文件；旧版安装是否涉及官方迁移 |
| 改 profile 补装 workflow | **这修改全局 `~/.config/openspec/config.json`，影响本机所有项目** |
