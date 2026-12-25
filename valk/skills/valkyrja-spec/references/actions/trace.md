# trace（只读，有放行语义）

> **何时读本文件**：执行 trace（pre-apply / pre-archive）时读；V1–V6 完整清单在 `references/trace-contract.md`。
> 本文件是 valkyrja-spec 的动作规程，只写「怎么做」；触发条件、确认门槛与宪法以 SKILL.md 为准。
> 文中路径均相对技能根目录（`templates/…` 即技能目录下的 templates/）。

针对**单个 change** 的追溯与一致性判定，输出逐条结果与总体放行结论。
两个强制触发时机：**apply 之前**（pre-apply）与**归档之前**（pre-archive），
两次都跑 V1–V5。归档门禁不是独立动作，它就是 trace 的强制触发时机之一。

> 注意与官方 `verify` workflow 区分：官方 verify 判定「**实现代码**是否匹配 change
> artifacts」；本动作判定「**PRD ↔ spec 的追溯闭环**」。二者互补，互不替代。

状态机：

```
propose 壳：欠账门 → 交接段现算 → 经确认委托官方 propose → 自动 trace (pre-apply) + 规划自检
   → apply 壳：放行查验 → 确认 → 委托官方 apply
   → verify 壳：委托官方 verify（实现 ↔ artifacts）→ V4.9 + 治理核对清单
   → 归档壳：trace (pre-archive) → 人工确认放行 → 代跑 openspec archive
   → post-archive verification (V6) → 提交提醒
```

**确定性实现**：V1–V5（含 V4.8–V4.11）已实现为本技能 `tools/trace.py`（随技能安装分发）。
**从当前已加载 `SKILL.md` 所在目录定位 `tools/trace.py`**，用完整路径执行：
`python3 "<当前技能目录>/tools/trace.py" . <change>`——项目根 `.` 是当前消费仓，
含空格的路径要加引号。不按项目/用户目录优先级另找副本：那可能调用不同版本的门禁。
宿主没给出技能路径时，查找顺序见 `references/hosts.md` 第三节；
多副本无法确认一致时报告歧义，脚本不存在时报工具故障，不冒称 trace 通过。
执行前先确认 `python3` 可用（Windows 无此别名时改用 `python` / `py -3`；需 ≥3.7）。
退出码 **0 = 放行 / 1 = 门禁 ERROR / 2 = 工具故障（输入损坏、环境缺失，门禁没跑完）**，
0/1 可作 CI 门禁，2 须先修输入或环境；归档壳调用时加 `--stage pre-archive`。按 V1.2 核对目标，离线夹具结果不得放行。
语义判断（拆分完整性、DEC 范围覆盖）不在脚本内，仍由人核对。
