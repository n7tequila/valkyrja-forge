# valkyrja-forge

**这是协议 / 技能源码仓，不是应用仓。** 主产出是三个 Codex / Claude Code 共用技能
（`valkyrja-prd` / `valkyrja-arch` / `valkyrja-spec`）与一个确定性门禁脚本
`trace.py`，安装到**别的**产品仓库里使用。本仓没有应用代码，也不消费自己的协议。

**命名分三层，别混**：协议叫 **valkyrja**（本文档里单说「valkyrja」即指它）；
承载它的 plugin 叫 **`valk`**（目录 `valk/`，命令 `/valk:prd|arch|spec`）；
技能名仍是 **`valkyrja-prd/arch/spec`**（plugin 形态下即 `valk:valkyrja-spec`）。
plugin 名短是为了敲命令，技能名长是为了在全局技能池里唯一——两者不必一致。

本仓同时托管第二个**互相独立**的 plugin `valk-tools`（`valk-tools/`）——个人工作
方式工具箱，跟人走不跟项目走。它与 valkyrja 协议**没有任何依赖关系**，只共享
git 历史：各自独立版本、独立安装卸载。**下面的纪律除特别注明外只约束 valkyrja**；
valk-tools 的纪律见 `valk-tools/README.md`。

## 第一纪律：三载体同源，任何规则只有一个权威副本

**检查条目（V1–V6 系列）的增删改必须同时改三处**，缺一即漂移：

- `valk/skills/valkyrja-spec/tools/trace.py` —— 可执行判定（终审）
- `valk/skills/valkyrja-spec/references/trace-contract.md` —— 详版契约
- `valk/skills/valkyrja-spec/SKILL.md` —— 摘要表（只留组名与结论，不复述判定细节）

理由与事故史见 trace-contract.md 头部的同步提醒，**不要在本文件复述规则本身**。
推广到全仓：一条规则需要在第二处被提到时，写指针、不写副本。
本仓已发生过七次镜像面漂移，每次的根因都是「同一条规则有了第二个可独立演化的副本」。

## 提交前必跑（确定性检查，不许凭印象跳过）

```bash
python3 tests/run_tests.py            # trace.py 回归，期望末行「失败 0」
python3 -m unittest discover -s tests -p 'test_*.py'  # 安装与跨宿主打包回归
bash scripts/check-sanitization.sh    # D6 脱敏门禁，期望「0 命中」
```

动了 `.claude-plugin/` 或准备发版时另加 `claude plugin validate .`。
改了 `valk/skills/` 准备发版时，另用 `evals/run_kilo.py` 至少一个模型复跑兼容宿主准入（README 写着「兼容 Kilo Code」）。
Codex 行为冒烟见 `evals/README.md`；模型行为检查不等于确定性 trace 全覆盖。
发版提交推送后打带说明的 tag 并推送：`<plugin>-v<版本>`（如 `valk-v0.14.0`、`valk-tools-v0.5.1`），
`git tag -a <tag> -m "<说明>" <提交> && git push origin <tag>`；两个 plugin 各打各的，同一提交同时发两版就打两个。

## 这是公开 MIT 仓：脱敏是硬门禁

客户名、客户缩写、内部项目名、试点的真实 change 名与业务词汇，一律不得出现在
任何入库文件中（**含 `docs/design/`**——历史上两次泄漏都发生在设计文档里）。
试点统一以「试点项目 / 试点仓」指代，示例用与真实项目无关的中性代号。
词表在 `~/.claude/valkyrja/d6-wordlist.txt`（私有，永不入库），由上面那条脚本扫描；
遇到新的敏感词先补词表、再清理正文。

## 目录职责

| 路径 | 是什么 | 编辑时注意 |
|---|---|---|
| `valk/skills/**` | valkyrja 的唯一真相源，随安装分发 | `SKILL.md` 每次调用全量进上下文——控制篇幅，判定细则进 `references/` |
| `valk/skills/*/templates/` | 落盘格式的权威 | 模板注释与 SKILL.md 曾经互相矛盾（交接单预存 Authority 块），改任一侧都要对账另一侧 |
| `valk/commands/*.md` | 斜杠入口，薄转接 | 只转发意图，**不复述特权与确认规则**——那是 SKILL.md 的唯一权威 |
| `tests/` | trace.py 回归夹具，以及安装、打包、交接脚本的单测 | **不随技能分发**（forge 开发资产）；新增检查分支就补场景 |
| `evals/` | 模型行为回归（Claude 用 `claude plugin eval`，Codex 用 `run_codex.py`） | **不随技能分发**；grader 只断言可观察后果、不复述规则，跑法见 `evals/README.md` |
| `docs/design/` | 设计定稿与演进记录 | 每次协议修订追加一行演进记录，注明来源：纸面推演 / 外部评审 / 真实运行 |
| `valk/` | valkyrja 协议的 plugin 根 | 根 `plugin.json` 是 portable 清单；`.claude-plugin/plugin.json` 保留 Claude 兼容 |
| `valk-tools/` | 第二个 plugin，与协议无关 | 自成一体：改它**只抬它自己的版本**，不动 `valk` 的；不受三载体同源纪律约束 |
| `.claude-plugin/` | 共用 marketplace 清单（列 `valk` 与 `valk-tools`）；由两宿主显式注册 | 每个 plugin 的根清单、Claude 兼容清单、marketplace 条目三处 `version` 必须一致；两个 plugin 仍独立版本，改了谁的内容就抬谁的版本 |

## 本地验证

技能改完不会自动生效。优先在临时消费仓验证，然后**开新会话**。
需要个人安装时用兜底脚本（不要与同一宿主的 plugin 安装并存）：

```bash
scripts/install-skills.sh --system --force
scripts/install-skills.sh --harness codex --system --force
```

plugin 是分发主路径，但每次改动都要 `/plugin marketplace update` 且需重启，
调试期不适用。**两种形态不要同时装**——会双注册（同一技能出现两次）。
Codex 的本地 marketplace 安装是按版本号缓存的副本，改了源码不会自动生效：
重跑 `codex plugin add valk@valkyrja-forge`（或 `valk-tools@valkyrja-forge`）刷新缓存，再开新会话。

## 语言与机读常量

协议与文档以中文为主；README 双语等价，改一侧必须同步另一侧。
基线节标题、处置枚举、例外记录关键词、`依据:` 前缀等**中文字面量是机读协议的一部分**，
清单见 trace-contract.md 的「机读常量表」——改一个字就会让消费仓以误导性的形态报错。
