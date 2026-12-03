# AI CLI 与 Magpie 模型网关

> **适用阶段**：已完成基础环境与运行时安装（参见 [持久化环境配置（统一操作手册）](./Environment.md)）的 macOS / Linux / Windows 设备。
>
> **核心目标**：明确 **Codex CLI** 与 **Claude Code** 的单来源安装与三层归属，清理冷启动临时目录，按需部署 **Magpie** 模型网关，并通过最小真实请求完成验收。

---

## 1. 三层归属模型：命令入口、实际二进制与版本管理者

排查“版本不生效”或“升级完还是旧版”时，必须分清三层结构：**命令入口**（`PATH` 找到的软链或包装脚本）、**实际二进制**（磁盘上真正执行的程序）与**版本管理者**（谁负责替换和升级它）。每台机器对同一工具**只保留一个来源**。

|工具与选定渠道|命令入口（`command -v` / `where`）|实际二进制位置|版本管理者与升级命令|单机约束|
|:---|:---|:---|:---|:---|
|**Codex · macOS Homebrew Cask**（macOS 默认）|`$HOMEBREW_PREFIX/bin/codex`（软链）|`$HOMEBREW_PREFIX/Caskroom/codex/<ver>/bin/codex`|**Homebrew**（无后台自更新）：`brew upgrade --cask codex`|同时生成 `zsh` 补全；切此渠道前删旧 npm / 独立版|
|**Codex · 官方独立安装器**（Linux 默认 / Mac 备选）|`~/.local/bin/codex`（软链）|`~/.codex/packages/standalone/current/bin/codex`（指向 `releases/<ver>`）|**Codex 独立安装器**（支持内置自更新或重跑 `https://chatgpt.com/codex/install.sh`）|不依赖 Node；切此渠道前移除 Homebrew / npm 副本|
|**Codex · npm 全局包**（Windows 默认 / 无代理兜底）|`<npm prefix>/bin/codex` 或 `%APPDATA%\npm\codex.cmd`|`node_modules/@openai/codex` 内对应平台原生二进制|**npm**：`npm install -g @openai/codex@latest`|需与正式 Node 24 绑定；Linux/macOS 外网恢复后可切回官方原生或 Homebrew|
|**Claude Code · 官方原生安装器**（三端默认）|`~/.local/bin/claude`（Windows 为 `%USERPROFILE%\.local\bin\claude.exe`）|`~/.local/share/claude/versions/<ver>`（或 Windows 原生版本目录）|**Claude Code 内置自更新**（后台自动更新，手工用 `claude update`）|官方首选、无需 Node；Linux/macOS 严禁加 `sudo` 运行 `install.sh`|
|**Claude Code · 平台包管理器**（Mac / Win 备选）|`$HOMEBREW_PREFIX/bin/claude` / WinGet 入口|`Caskroom/claude-code/<ver>/claude` / WinGet 安装目录|**Homebrew / WinGet**：`brew upgrade --cask claude-code` 或 `winget upgrade -e --id Anthropic.ClaudeCode`|不后台自更新，适合希望统一由系统包管理器控版本的设备|
|**Claude Code · npm 全局包**（仅无代理冷启动兜底）|`<bootstrap-node 或 npm prefix>/bin/claude`|依赖 Node 22+ 运行|**npm**：`npm install -g @anthropic-ai/claude-code@latest`|外网恢复后建议切回官方原生版并删掉 `~/.local/bootstrap-node`|

> 核验三层归属：macOS / Linux 运行 `python3 launch/tools/envctl.py status` 或 `which -a codex claude && ls -la "$(command -v codex)" "$(command -v claude)"`；若按 [Environment.md 附录 A](./Environment.md#附录-a-可选多版本管理方案-mise) 启用了 `mise` 托管 `codex`，其入口位于 `~/.local/share/mise/shims/codex`，同样须与上表其他渠道互斥。

---

## 2. 单来源安装与清理冷启动残留

优先使用统一工具按当前系统自动拉齐官方默认渠道（已存在健康安装时默认复用）：

```bash
python3 launch/tools/envctl.py install --only codex,claude
```

需要手工选择备选渠道时，每台机器二选一、不混装：

### 2.1 Codex CLI

- **macOS 默认（Homebrew Cask）**：`brew install --cask codex`
- **Linux 默认（官方独立安装器，macOS 偏好自更新亦可选）**：`curl -fsSL https://chatgpt.com/codex/install.sh | sh`
- **Windows 默认（npm 全局包）**：`npm install -g @openai/codex@latest`
- **仅无代理直连受限兜底**：在正式 Node 24 下运行 `npm install -g --registry=https://registry.npmmirror.com @openai/codex@latest`

### 2.2 Claude Code

- **macOS / Linux 默认（官方原生，支持后台自更新；严禁加 `sudo`）**：`curl -fsSL https://claude.ai/install.sh | bash`
- **Windows 默认（官方 PowerShell 原生）**：`irm https://claude.ai/install.ps1 | iex`（备选 `winget install -e --id Anthropic.ClaudeCode`）
- **macOS 备选（Homebrew Cask）**：`brew install --cask claude-code`
- **仅无代理过渡**：在正式 Node 24 下用 `npmmirror` 安装 `@anthropic-ai/claude-code@latest`，外网恢复后切回官方原生版并卸载 npm 全局包。

### 2.3 确认单来源并清理 `~/.local/bootstrap-node`

核验 `codex` 与 `claude` 各自仅有一个生效入口、且不再指向冷启动临时目录：

```bash
which -a codex || true
which -a claude || true
ls -la "$(command -v codex)" "$(command -v claude)" 2>/dev/null || true
```

确认无冲突后再清理冷启动目录（若正在使用冷启动会话，删除后不影响当前进程，重开终端自动切至正式版）：

```bash
if [ -d "$HOME/.local/bootstrap-node" ]; then
  rm -rf "$HOME/.local/bootstrap-node"
fi
```

---

## 3. 安装并接入 Magpie 模型网关（可选）

按需安装 [yetone/magpie](https://github.com/yetone/magpie) 统一管理多模型 Provider 与双 CLI 绑定。**人工配合**：输入 API Key、订阅登录或备份恢复口令。

### 3.1 安装与注册守护服务

通过 `python3 launch/tools/envctl.py install --only magpie`（或手工执行对应构建）安装：

```bash
# macOS / Linux 桌面默认构建：
curl -fsSL https://usemagpie.ai/install.sh | sh

# 无图形界面的 Linux 服务器改用终端构建（二选一）：
# curl -fsSL https://usemagpie.ai/install.sh | sh -s -- --tui
```

注册并启动常驻服务：

```bash
magpie --version
magpie daemon install --web
magpie daemon start
magpie daemon status
curl --noproxy '*' -fsS http://127.0.0.1:3425/
```

若启用了代理，先按 [Proxy.md 的 Magpie 后台服务配置](./Proxy.md#magpie-后台服务) 写入代理（直连 `4/4` 跳过）。本机查看登录地址请运行 `magpie daemon status`，**严禁将带 key 的 Web URL 写入仓库、日志或交接报告**。

### 3.2 接入 Provider（三选一）

- **路径 A：新建本机配置（默认）**：在 Web Providers 页面添加 API Key、Relay 或订阅。命令行无回显添加 DeepSeek 示例：

```bash
if [ -z "${DEEPSEEK_API_KEY:-}" ]; then
  printf 'DeepSeek API key: ' >&2
  stty -echo; IFS= read -r DEEPSEEK_API_KEY; stty echo; printf '\n' >&2
fi
: "${DEEPSEEK_API_KEY:?需要有效的 DeepSeek API key}"
magpie provider add deepseek "$DEEPSEEK_API_KEY"
unset DEEPSEEK_API_KEY
```

OpenAI 兼容 Relay 示例：

```bash
: "${RELAY_BASE_URL:?提供包含实际 API 前缀的 Relay 地址}"
: "${RELAY_API_KEY:?提供 Relay API key}"
magpie provider add relay "url=$RELAY_BASE_URL" "key=$RELAY_API_KEY"
unset RELAY_API_KEY
```

- **路径 B：恢复旧设备加密备份**（保留本机 `.codex` / `.claude` 目录）：

```bash
: "${MAGPIE_BACKUP:?提供本机已安全接收的 Magpie 备份路径}"
magpie restore --no-agents --no-library "$MAGPIE_BACKUP"
magpie daemon restart
```

- **路径 C：经 SSH 隧道复用远端 Magpie 网关**：

```bash
: "${MAGPIE_SSH_TARGET:?提供 user@host}"
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:13425:127.0.0.1:3425 "$MAGPIE_SSH_TARGET"
```

在另一终端接入：

```bash
: "${MAGPIE_GATEWAY_KEY:?通过安全渠道提供远端网关调用凭据}"
magpie provider add remote-magpie url=http://127.0.0.1:13425/v1 "key=$MAGPIE_GATEWAY_KEY"
unset MAGPIE_GATEWAY_KEY
```

### 3.3 绑定双 CLI 默认模型并清理冷启动变量

```bash
magpie models codex
magpie models claude

: "${CODEX_MODEL_ID:?从 magpie models codex 中选择完整模型 ID}"
: "${CLAUDE_MODEL_ID:?从 magpie models claude 中选择完整模型 ID}"
magpie codex "$CODEX_MODEL_ID"
magpie claude "$CLAUDE_MODEL_ID"
magpie codex
magpie claude
```

**清理冷启动直连残留（关键）**：

- 移除当前终端与 Shell 配置中临时导出的 `ANTHROPIC_BASE_URL`、`ANTHROPIC_AUTH_TOKEN`、`ANTHROPIC_API_KEY`、`ANTHROPIC_MODEL`、`ANTHROPIC_DEFAULT_*_MODEL`、`OPENAI_API_KEY`、`BOOTSTRAP_OPENAI_API_KEY`，防止环境变量覆盖 Magpie 路由。
- 若冷启动时写过 `[model_providers.bootstrap]`，确认 `magpie codex` 生效后移除该临时段并重开 Agent 终端。
- 如需撤销 Magpie 绑定：`magpie codex default && magpie claude default`。

---

## 4. 真实请求冒烟验收

网络可达或 `--version` 正常**不代表**模型授权与真实请求成功，必须单独执行最小真实对话验证（看到模型实际返回 `OK` 才算通过）：

```bash
smoke_dir="$(mktemp -d)"
codex exec --skip-git-repo-check -C "$smoke_dir" '只回复 OK，不调用工具，也不修改文件。'
(cd "$smoke_dir" && claude -p '只回复 OK，不调用工具，也不修改文件。' --max-turns 1)
rm -rf "$smoke_dir"
```

若启用了 Magpie，同时在 Magpie 中核对两次请求命中的 provider 与模型 ID。完成后返回 [Environment.md 第 5 节](./Environment.md#_5-四维验收、脱敏交接与日常升级) 输出完整脱敏交接报告。
