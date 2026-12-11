# view（阅读稿，只读导出）

> **何时读本文件**：生成技术地基阅读稿时，动手前读。
> 本文件是 valkyrja-arch 的动作规程，只写「怎么做」；触发条件、确认门槛与宪法以 SKILL.md 为准。
> 文中路径均相对技能根目录（`templates/…` 即技能目录下的 templates/）。

把技术地基合成一份**给人看**的阅读稿。它是派生导出物，**不是技术依据**：本技能任何动作
都不读回它；不改任何治理文件，也不刷新 STATUS（不是状态变化）。只在用户主动要时生成。

1. **现场扫描**（不看 STATUS）：decisions/、conventions/、contracts/、inventory.md、
   backlog.md、discussions/。
2. **还没定的只收四样**：没有 accepted 且带 `foundational: stack` / `layout` 的 ADEC
   （地基缺口）；没被任何 accepted ADEC 引用过的 ADISC（在议，只写摘要）；ADISC 中
   「应回流上游」且未被后续记录明确处理的条目；backlog 全部候选（不判断触发条件是否已成立）。
   已关闭的回流事项不计入待办；若保留历史原文，须附已处理状态。
   版本落后、投影一致性等体检结论不收，归 check。
3. **确认输出的真实路径（独立步骤，做完才许生成与写入）**：输出路径默认
   `docs/architecture/views/architecture.md`（覆盖旧稿），用户指定安全路径则从之。在项目根目录
   用命令工具只读解析它的真实路径，不凭目录名判断，例如
   `python3 -c 'import os,sys;print(os.path.realpath(sys.argv[1]))' docs/architecture/views/architecture.md`
   （文件或父目录尚不存在也能解析；只跑读命令，不建目录）。按解析结果比对：不得落在
   `docs/architecture/` 中 `views/` 以外的位置或产品侧工作区（`docs/product/initiatives/`、
   `docs/product/baselines/`），也不得与本次读取的任何源文件是同一真实路径。
   **冲突就停止，不写任何文件**——不替换软链、不改道写到别处——回复写明真实路径与冲突，
   请用户换路径。命令工具不可用时同样不写，说明无法确认真实路径。
4. **按 `templates/reading-view.md` 生成并写到第 3 步确认的路径**：分节、各节收什么与
   逐字/摘要界线以模板为准。
5. **落盘后用工具自检，再返回路径**（不凭记忆比对）：回复必须写明「输出的真实路径：<第 3 步
   解析结果>」。用检索工具在生成稿里按来源原文逐条
   精确查找 ADEC 的 Decision 段与契约的兼容规则；再查汉字旁的半角标点（正则如
   `\p{Han}[,:;()]|[,:;()]\p{Han}`），来源那里是全角的改回全角。有出入就改回原文，改完再查一遍。
