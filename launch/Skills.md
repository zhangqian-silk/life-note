# Agent Skills 与通用工程规范

> **定位**：面向 Claude Code、Codex、Antigravity 等 Coding Agent 的精简可执行 Skill 资产包（`launch/skills/`）与通用全局规则模板（`launch/config/global-agents-rules.md`），作为新设备初始化的最后一环，通过 `envctl.py skills` 在多端一键观测与同步。

---

## 1. 设计理念：面向新一代前沿模型做减法

在前沿推理与多模态模型已内化基础工程常识的背景下，本目录坚持**高信噪比、低体积、强边界**三项原则：

1. **个人长期偏好下沉为全局规则**：中文回复、英文 GitHub 协作、系统根治优先、ROI 分层兜底、反过度防御、小粒度 commit / PR 等长期基线应写在全局 `AGENTS.md` / `CLAUDE.md`（100% 生效），不再依赖 Skill 概率触发。
2. **只保留真正拉高上限或带确定性资产的 Skill**：移除已被模型内化的泛化流程（如纯文字 `doc-coauthoring`、与工程质量重叠的独立 `test-driven-development`），并裁掉 1.6MB 的静态 CSV 模板检索库，让每个 Skill 体积控制在几十 KB 内。
3. **工具无关与强制证据闭环**：浏览器验证不绑死单一外部 CLI，优先使用当前 Agent 原生浏览器工具 / MCP，并保留跨平台进程组隔离的 `with_server.py` 起服脚本。

---

## 2. 当前维护的 3 个精选 Skill

全部位于 `launch/skills/`，由仓库单测 `scripts/test-envctl.py` 强门禁校验（frontmatter、120 行预算、64KB 体积上限与引用脚本完整性）：

|Skill|目录|核心定位与价值|
|:---|:---|:---|
|**`engineering-quality`**|`launch/skills/engineering-quality/`|方案设计、根治修复、反过度防御、ROI 分层兜底（主路径稳 / 低频 Fail-closed / 极端留可诊断现场）、风险分级验证、clean-base 归因与证据型代码审查|
|**`frontend-design`**|`launch/skills/frontend-design/`|反 AI Slop 硬性负面清单、Design Token 与语义化无障碍纪律，以及强制性的真实浏览器多视口 + 明暗主题视觉自审闭环（Finish Gate）|
|**`web-verification`**|`launch/skills/web-verification/`|工具无关的真实浏览器验证（原生浏览器/MCP → Playwright → `browser-use`）、跨平台 `scripts/with_server.py` 起服脚本、console/network 断言与仓库外截图取证|

---

## 3. 多端观测与一键同步（`envctl.py skills`）

`launch/tools/envctl.py` 内置跨客户端 Skill 观测与安全同步能力，自动扫描本机已安装的客户端目录（`~/.claude/skills`、`~/.codex/skills`、`~/.agents/skills`、`~/.gemini/antigravity/skills`）：

```bash
# 1. 只读检查各端同步状态（SYNCED / OUTDATED / MISSING，并列出各端额外/旧版 Skill）
python3 launch/tools/envctl.py skills status
python3 launch/tools/envctl.py skills status --json

# 2. 预览同步计划（不修改磁盘）
python3 launch/tools/envctl.py skills sync --dry-run

# 3. 同步到本机已检测到的全部客户端（或通过 --target 指定，如 --target codex,claude）
python3 launch/tools/envctl.py skills sync
python3 launch/tools/envctl.py skills sync --target codex,claude --yes
```

> **安全边界**：`skills sync` 仅用临时目录原子替换仓库维护的同名 Skill，**绝不自动删除**目标客户端已有的额外或旧版 Skill（例如历史遗留的 `browser-workflows`、`doc-coauthoring`、`test-driven-development`），仅在输出中提示供人工决定是否清理；隐藏目录（如 `.system`）会被自动忽略。

---

## 4. 通用全局工程规则模板

个人长期通用的工程与协作原则沉淀在 `launch/config/global-agents-rules.md`（100% 脱敏，不含任何私密仓库或主机信息），涵盖：

- 简体中文回复与英文 GitHub 协作；
- 系统整体演进优先与 ROI 分层兜底（Fail-closed + 可诊断现场）；
- 反过度防御（避免冗余兜底、层层防御分支与无根据双轨兼容）；
- 小粒度 commit、零冲突并行 PR 切片与 `Refs` / `Closes` 规范；
- clean-base 基线归因、换 HEAD 重跑检查与公开隐私底线。

新设备初始化完成 AI CLI 后，可按需将其内容并入本机 `~/.claude/CLAUDE.md`、`~/.codex/AGENTS.md` 或对应项目级指令文件。
