# catalog（约定目录）

> **何时读本文件**：执行 adopt，或 check 核对采纳副本的 catalog 版本时读。
> 本文件是 valkyrja-arch 的约定目录规则，只写「怎么做」；触发条件、确认门槛与宪法以 SKILL.md 为准。
> 文中路径均相对技能根目录（`templates/…` 即技能目录下的 templates/）。

位于本技能 `references/conventions/`，**按需加载，不随 SKILL.md 进入上下文**。
条目按 concern × stack 两轴组织，frontmatter 契约与许可证纪律见
[references/conventions/README.md](references/conventions/README.md)。

**多源（D12 切片一）**：除内置 catalog 外，私有根下每个 `<源名>/` 子目录是一个
**私有源**——条目格式与内置完全同构，把私有 catalog 仓 clone 或软链到私有根即可
（不受 skill 升级覆盖）。私有源按三步定位：
1. adopt 时显式给出的源路径；
2. 设了环境变量 `VALKYRJA_CATALOG_ROOT` 时只认 `$VALKYRJA_CATALOG_ROOT/<源名>/`；
3. 否则依次看默认位置 `~/.agents/valkyrja/catalog/<源名>/` 与旧位置 `~/.claude/valkyrja/catalog/<源名>/`
   （0.15 及以前的默认，继续兼容；用到时提示迁到默认位置）。两处都有同名源时报告歧义，不挑一份用。
   宿主沙箱读不到用户目录时，用 `VALKYRJA_CATALOG_ROOT` 指向工作区内路径，或按「源不可达」显式跳过。

所指定的位置不可达时直接报告，不偷偷换到别处找同名源。

- **指纹带源**：私有源副本写 `adopted-from: <条目id>@<版本> (source: <源名>)`；
  无 `(source: …)` 即内置 catalog——既有指纹向后兼容，不需迁移。
- check 按源名解析比对版本；**源不可达显式报「跳过（源不可达）」**，
  不得静默通过（D12 问题③的降级语义随本切片生效）。
- 许可证纪律在多源下的精化：`license-unknown` 仍**不得 adopt 入任何仓**；
  `local-only` 的准确含义是**不得公开分发**（公开仓只放 stub）——其全文
  住私有源，在许可允许下（如自有内容）**可 adopt 入私有项目仓**。
核心纪律（宪法 8 + D6）：
- 出处四字段（source / license / modified / status）**收集时**标注，缺一不入库；
- `license-unknown` 条目**不得被 adopt 入任何仓**；`local-only` 的含义是
  **不得公开分发**（公开仓只放 stub，全文住私有源），许可允许时
  **可 adopt 入私有项目仓**——见上方多源节，两条规则以此处为准；
- 条目内容以「选择 + 绑定 + 增量」为主，不整段重抄已有公开资料；
- 源自真实项目的条目入库前**去业务化**：模式出仓、领域不出仓；
  客户名与内部项目名一律脱敏（自有项目统一以「内部项目」指代）。
