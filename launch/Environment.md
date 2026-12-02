# 新设备开发环境配置（Linux / macOS）

> 目标：在全新 macOS 电脑或 Linux 服务器上，先由人工用 3 分钟跑起第一个引导 Agent（支持无代理直连或已有代理），再把本文交给 Agent 自动完成整套持久化开发环境、代理、Zsh、双 Agent CLI 与 Magpie 网关的安装与验收。Windows 原生环境见 [Windows 专区](./windows/index.md)。

文档分为两段：

- **第 0 节（给人直接复制执行）**：纯净电脑冷启动——配置代理环境变量（可选）、免代理/有代理安装 Claude Code 或 Codex、API Key 直连启动、复制交接指令。
- **第 1–11 节（给 Agent 读取并执行）**：面向 Agent 的幂等初始化协议，区分 **macOS 持久工作站** 与 **Linux 持久服务器**，覆盖系统工具、代理与服务环境变量、Git/SSH/GitHub CLI、Zsh 配套、Node/Python(`uv`)/Docker/可选 Go、持久化底座、Magpie 接入与端到端验收。

## 0. 纯净新机冷启动（人工直接复制执行）

拿到一台全新的 macOS 或 Linux 服务器时，本机还没有任何 Agent、Homebrew 或 nvm。按下面 4 步顺序复制执行即可拉起引导 Agent；以下所有命令在 macOS 默认 `zsh` 和 Linux 默认 `bash` 中均可直接运行。

> 极简 Linux 容器如果连 `curl` 或 `tar` 都没有，先补装基础命令：Ubuntu/Debian 执行 `sudo apt-get update && sudo apt-get install -y curl ca-certificates tar`，Fedora 执行 `sudo dnf install -y curl ca-certificates tar`。macOS 原生自带 `curl` 与 `tar`。

### 0.1 （可选）已有代理时：配置终端代理环境变量

如果你手头已经有可用代理（例如局域网代理网关、SSH 转发端口、或本机已启动的 Clash 端口），先在当前终端导出代理变量；**没有代理请直接跳过本小节进入 0.2**。

```bash
# 按实际地址替换（支持 http://IP:端口 或 socks5h://IP:端口）
export SETUP_PROXY_URL="http://127.0.0.1:7890"
export HTTP_PROXY="$SETUP_PROXY_URL"
export HTTPS_PROXY="$SETUP_PROXY_URL"
export http_proxy="$SETUP_PROXY_URL"
export https_proxy="$SETUP_PROXY_URL"
export ALL_PROXY="$SETUP_PROXY_URL"
export all_proxy="$SETUP_PROXY_URL"
export NO_PROXY="localhost,127.0.0.1,::1,10.0.0.0/8,172.16.0.0/12,192.168.0.0/16"
export no_proxy="$NO_PROXY"

# 验证代理是否连通
curl -fsSLI --max-time 8 https://github.com | head -n 1
```

需要临时取消代理（改走直连）时执行：

```bash
unset SETUP_PROXY_URL HTTP_PROXY HTTPS_PROXY http_proxy https_proxy ALL_PROXY all_proxy
```

> 这些变量仅对当前终端生效；后续 Agent 会在第 3 节和 [代理软件与订阅配置](./Proxy.md) 中把代理持久化到 Zsh 与后台服务。

### 0.2 安装临时 Node.js 24 LTS 与引导 Agent（无代理可用）

Claude Code 当前要求 `Node >= 22`，Ubuntu 自带 `apt` 源版本往往偏旧，且全新机器在无代理时访问 GitHub / `nvm` 安装脚本容易超时。下面直接下载平台对应的 Node 24 LTS 压缩包到 `~/.local/bootstrap-node`（无需 `sudo`、无需 Homebrew、无需 GitHub）：

- **无代理 / 国内网络**：直接复制执行（默认走 `npmmirror` 镜像）。
- **已有代理或海外直连**：执行前加一行 `export NODE_MIRROR="https://nodejs.org/dist"` 和 `export NPM_BOOTSTRAP_REGISTRY="https://registry.npmjs.org"`。

```bash
(
  set -eu
  NODE_MIRROR="${NODE_MIRROR:-https://npmmirror.com/mirrors/node}"
  case "$(uname -s)" in
    Darwin) os=darwin ;;
    Linux)  os=linux ;;
    *) printf '不支持的系统: %s\n' "$(uname -s)" >&2; exit 1 ;;
  esac
  case "$(uname -m)" in
    arm64|aarch64) arch=arm64 ;;
    x86_64|amd64)  arch=x64 ;;
    *) printf '不支持的架构: %s\n' "$(uname -m)" >&2; exit 1 ;;
  esac
  tarball="$(curl -fsSL "$NODE_MIRROR/latest-v24.x/SHASUMS256.txt" \
    | awk -v suf="-${os}-${arch}.tar.gz" 'substr($2, length($2)-length(suf)+1) == suf { print $2; exit }')"
  [ -n "$tarball" ] || { printf '未找到匹配平台 (%s-%s) 的 Node 24 安装包\n' "$os" "$arch" >&2; exit 1; }
  tmp_dir="$(mktemp -d)"
  trap 'rm -rf "$tmp_dir"' EXIT
  curl -fL --retry 3 "$NODE_MIRROR/latest-v24.x/$tarball" -o "$tmp_dir/$tarball"
  mkdir -p "$HOME/.local/bootstrap-node"
  tar -xzf "$tmp_dir/$tarball" -C "$HOME/.local/bootstrap-node" --strip-components=1
)
export PATH="$HOME/.local/bootstrap-node/bin:$PATH"
node -v && npm -v
```

接着在 **Claude Code** 和 **Codex CLI** 中二选一安装（无代理冷启动优先推荐 **Claude Code**，可直接接入 DeepSeek 等国内免代理 Anthropic 兼容接口）：

```bash
NPM_BOOTSTRAP_REGISTRY="${NPM_BOOTSTRAP_REGISTRY:-https://registry.npmmirror.com}"

# 选项 A：安装 Claude Code（无代理场景推荐）
npm install -g --registry="$NPM_BOOTSTRAP_REGISTRY" @anthropic-ai/claude-code@latest
claude --version

# 选项 B：安装 Codex CLI（已有代理或有 Responses API 兼容中转时可选）
npm install -g --registry="$NPM_BOOTSTRAP_REGISTRY" @openai/codex@latest
codex --version
```

> `~/.local/bootstrap-node` 仅用于冷启动；后续 Agent 完成 `nvm` 与正式 Node LTS 安装后，会在第 6 节重装正式版 CLI 并清理临时目录，避免双份 Node 冲突。

### 0.3 通过 API Key 启动引导 Agent

为了避免明文密钥进入 Shell 历史，建议按下面模板交互输入密钥或从安全剪贴板粘贴（也可以临时用环境变量传入，后续接入 Magpie 时再统一清理）。

#### 方式 A1：Claude Code 无代理直连（DeepSeek 等国内 Anthropic 兼容接口）

以 DeepSeek 官方 Anthropic 兼容端点为例（也可替换为任意国内/自建 Anthropic 兼容端点与模型名）：

```bash
export ANTHROPIC_BASE_URL="https://api.deepseek.com/anthropic"
export ANTHROPIC_MODEL="deepseek-chat"
export ANTHROPIC_DEFAULT_SONNET_MODEL="deepseek-chat"
export ANTHROPIC_DEFAULT_OPUS_MODEL="deepseek-reasoner"
export ANTHROPIC_DEFAULT_HAIKU_MODEL="deepseek-chat"
export CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1

printf '请输入 API Key（输入时不回显）: '
stty -echo; IFS= read -r ANTHROPIC_AUTH_TOKEN; stty echo; printf '\n'
export ANTHROPIC_AUTH_TOKEN

claude
```

#### 方式 A2：Claude Code 官方 Anthropic API Key（需代理或海外直连）

```bash
printf '请输入 Anthropic API Key（输入时不回显）: '
stty -echo; IFS= read -r ANTHROPIC_API_KEY; stty echo; printf '\n'
export ANTHROPIC_API_KEY

claude
```

#### 方式 B1：Codex CLI 官方 OpenAI API Key（需代理或海外直连）

```bash
printf '请输入 OpenAI API Key（输入时不回显）: '
stty -echo; IFS= read -r OPENAI_API_KEY; stty echo; printf '\n'
printf '%s' "$OPENAI_API_KEY" | codex login --with-api-key
unset OPENAI_API_KEY

codex
```

#### 方式 B2：Codex CLI 无代理接入自定义兼容接口（需支持 OpenAI Responses API）

Codex CLI 默认走 OpenAI Responses 协议（`wire_api = "responses"`）。如果你有国内可直连且支持 Responses API 的网关/服务商，先写入临时 provider 配置再启动（如果只有 Anthropic 兼容或纯 Chat Completions 接口，请改用上面的方式 A1）：

```bash
mkdir -p "$HOME/.codex"
if [ ! -e "$HOME/.codex/config.toml" ]; then
cat > "$HOME/.codex/config.toml" <<'EOF_CODEX'
model = "你的模型ID"
model_provider = "bootstrap"

[model_providers.bootstrap]
name = "Bootstrap Provider"
base_url = "https://你的Responses兼容网关/v1"
wire_api = "responses"
env_key = "BOOTSTRAP_OPENAI_API_KEY"
EOF_CODEX
fi

printf '请输入网关 API Key（输入时不回显）: '
stty -echo; IFS= read -r BOOTSTRAP_OPENAI_API_KEY; stty echo; printf '\n'
export BOOTSTRAP_OPENAI_API_KEY

codex
```

### 0.4 复制给 Agent 的接管启动指令

引导 Agent 启动后，直接复制下面这段指令发给它（按实际情况填好方括号里的选项），后续全部由 Agent 接管：

```text
请作为新设备初始化 Agent，完整阅读以下文档并严格按其中第 1–11 节协议执行本机持久化环境配置：
- 主入口：https://zhangqian-silk.github.io/life-note/launch/Environment.html
  （或仓库原文 launch/Environment.md、launch/Proxy.md、launch/Zsh.md；若已 clone life-note 仓库则直接读本地文件）

我的本次配置参数：
- 设备定位：[macOS 长期工作站 / Linux 长期开发服务器]
- 网络策略：[已有代理环境变量 / 需安装代理软件并导入订阅 / 暂不装代理，先走国内镜像]
- Git 身份：[姓名] <[邮箱]>
- 可选组件：Docker=[需要/暂不]，Go=[需要/暂不]，Magpie=[新建本机/恢复备份/复用远端/暂不]

执行要求：
1. 先执行第 1 节环境探测与备份，向我汇报本机现状和缺省参数确认表，再按阶段推进。
2. 遇到 sudo、密码、API Key、订阅链接、浏览器登录等交互项时停下来明确提示我操作。
3. 每阶段做实际命令验收，不跳过失败步骤；完成后输出第 10 节要求的交接报告（严禁泄露任何密钥或订阅链接）。
```

---

## 1. 给执行 Agent 的初始化协议

> 以下内容面向执行初始化的 Agent（Claude Code / Codex 等）。请把第 1–11 节视为严格的状态机：按阶段顺序推进、先探测后修改、先备份再写入、每阶段先验收再进入下一阶段。

### 1.1 目标组件与平台分流矩阵

|模块|macOS 持久工作站|Linux 持久服务器|说明|
|---|---|---|---|
|系统基础工具|Xcode CLT + Homebrew + `git`、`git-lfs`、`gh`、`jq`、`ripgrep`、`tmux`、`tree`、`htop`、`rsync`、`wget`、`python`、`pkgconf`|`apt`/`dnf` 安装 `ca-certificates`、`curl`、`wget`、`git`、`git-lfs`、`gh`、`openssh-client`、`zsh`、`jq`、`ripgrep`、`tmux`、`tree`、`htop`、`rsync`、`vim`、`python3`、`build-essential`、`pkg-config`、`gzip`、`unzip`|已有可用版本优先复用|
|网络与代理|Clash Verge Rev（桌面订阅 + 系统代理）或复用已有代理环境变量|Mihomo（官方二进制 + 订阅自动更新 + `systemd --user`）或复用已有代理环境变量；无代理时走国内镜像|`~/.config/life-note/proxy.env` 统一持久化|
|身份与 Git|`git config --global` + `~/.gitignore_global` + SSH `ed25519` + macOS Keychain + `gh auth`|`git config --global` + `~/.gitignore_global` + SSH `ed25519` + 保活配置 + `gh auth`|保留已有身份与密钥，绝不覆盖私钥|
|Shell 与终端|Zsh + Oh My Zsh + Powerlevel10k + 插件 + `fzf` + `zoxide` + `MesloLGS NF` 字体|同左（字体装在发起 SSH 的本机终端）+ `~/.zshenv` 非交互 PATH 兜底|详见 [Zsh 环境配置](./Zsh.md)|
|语言与容器|nvm + Node LTS + `npm`/`pnpm` + Python 3 + `uv` + Docker Desktop + 可选 Go|nvm + Node LTS + `npm`/`pnpm` + Python 3 + `uv` + Docker Engine/Compose + 可选 Go|从第 0 节临时 Node 平滑迁至 nvm|
|持久化底座|`~/.zprofile` + `launchd` 常驻服务 + SSH Keychain + 防休眠指引|`loginctl enable-linger` + `~/.config/environment.d/` 服务代理继承 + `tmux` 长会话|保证重启/断网/登出后工作流不断|
|AI Agent 与网关|nvm 下 npm 安装 Codex + Claude Code，接入 Magpie（默认构建）|nvm 下 npm 安装 Codex + Claude Code，接入 Magpie（`--tui` 构建）|切换后清理第 0 节临时直连变量|

### 1.2 执行阶段与依赖顺序

1. **Phase 1（探测与备份）**：识别 OS / 架构 / 权限 / 网络 / 已有工具与第 0 节临时 bootstrap 状态，仓库外备份旧配置。
2. **Phase 2（基础工具与网络）**：先装系统基础包；若用户提供代理订阅或需要访问外网源，立即执行 [代理软件与订阅配置](./Proxy.md) 打通代理，再继续后续下载。
3. **Phase 3（Git、SSH 与 GitHub CLI）**：配置提交身份、全局忽略文件、SSH 密钥与连接保活、`gh` 授权。
4. **Phase 4（Zsh 与 Node LTS）**：执行 [Zsh 环境配置](./Zsh.md) 第 1–13 节，完成 Zsh 生态与 `nvm`/Node LTS/`pnpm`。
5. **Phase 5（正式双 Agent CLI）**：在 nvm 管理的 Node 下安装/补齐 `@openai/codex` 与 `@anthropic-ai/claude-code`，验证 PATH 后清理 `~/.local/bootstrap-node`。
6. **Phase 6（Python / `uv`、Docker 与可选 Go）**：补齐现代 Python 工具链、容器运行时与按需 Go 环境。
7. **Phase 7（持久化运行配置）**：按平台落盘 Linux `linger` + `environment.d` + `tmux` 或 macOS `launchd` + Keychain。
8. **Phase 8（Magpie 网关与模型切换）**：安装并启动 Magpie，接入 provider，切换 Codex/Claude 默认模型并清理第 0 节临时环境变量。
9. **Phase 9（验收与交接）**：执行全链路版本、持久化、代理、Docker 与双 Agent 真实对话冒烟测试，输出脱敏交接报告。

### 1.3 强制约束（红线）

- **逐节执行并验证**：命令失败先查明根因再继续，严禁把多个章节拼成一个大脚本盲跑。
- **幂等合并，不粗暴覆盖**：保留已有代理、PATH、Git 身份、SSH 密钥、MCP、skills 和其他 provider；重复执行先检查目标是否已存在。
- **凭据隔离**：API Key、订阅链接、备份口令、含 key 的 Web URL 严禁写入仓库、日志、命令历史或交接报告；本文变量名和示例域名均不是真实凭据。
- **区分安装与可用**：不要把 `--version` 通过或 `/v1/models` 返回当成“模型调用成功”；有 `sudo` 或浏览器交互时主动请用户完成，其余独立步骤可先推进，未完成项明确写入最终报告。

### 1.4 提前确认的参数清单

|参数|用途|获取方式|
|---|---|---|
|系统、架构、普通用户名、`sudo` 是否可用|决定包管理器与持久化分支|本机自动检测|
|`DEVICE_ROLE`（macOS 工作站 / Linux 服务器）|决定桌面软件 vs 服务端持久化项|用户指定或本机检测|
|`NETWORK_MODE`（已有代理 / 装订阅客户端 / 无代理镜像）|决定第 3 节代理路径与镜像变量|本机检测 + 用户确认|
|`GIT_USER_NAME`、`GIT_USER_EMAIL`|Git 提交身份|优先保留已有值，缺失问用户|
|`PROXY_SUBSCRIPTION_URL`、内部直连域名、内部 CA（如需）|配置 Clash Verge Rev / Mihomo 与 `NO_PROXY`|用户安全提供|
|可选组件开关（Docker、Go、Magpie 模式）|避免在轻量机器上装不需要的重型组件|默认 Docker=是、Go=按需、Magpie=本机新建|
|Provider 来源（API Key / 内部 Relay / 订阅 / Magpie 备份 / 远端网关）|决定第 9 节接入路径|用户实际拥有为准|
|Codex 与 Claude Code 各自默认模型 ID|第 9.3 节模型绑定|从 `magpie models` 实际结果选取|

### 1.5 本机探测与配置备份

先运行只读探测命令，摸清现状（包括是否处于第 0 节冷启动状态）：

```bash
uname -s
uname -m
id -un
printf 'SHELL=%s\n' "$SHELL"
if [ -f /etc/os-release ]; then cat /etc/os-release; fi
printf 'PROXY_ENV=%s\n' "${HTTPS_PROXY:-${https_proxy:-none}}"
[ -d "$HOME/.local/bootstrap-node" ] && printf 'BOOTSTRAP_NODE=present\n' || printf 'BOOTSTRAP_NODE=absent\n'
for tool in zsh git git-lfs gh ssh curl wget jq rg tmux tree htop rsync python3 uv node npm pnpm go docker codex claude magpie; do
  printf '%-10s %s\n' "$tool" "$(command -v "$tool" 2>/dev/null || printf 'missing')"
done
```

开始修改任何文件前，把本机已有的配置文件备份到**仓库之外**的隔离目录（目录权限 `700`，敏感文件权限 `600`，仅备份已存在文件并记录路径）：

```bash
backup_dir="$HOME/.config/life-note/backups/$(date +%Y%m%d-%H%M%S)"
umask 077
mkdir -p "$backup_dir"
chmod 700 "$backup_dir"
for f in \
  "$HOME/.zshrc" "$HOME/.zprofile" "$HOME/.zshenv" "$HOME/.bashrc" "$HOME/.profile" \
  "$HOME/.gitconfig" "$HOME/.gitignore_global" "$HOME/.ssh/config" "$HOME/.tmux.conf" \
  "$HOME/.codex/config.toml" "$HOME/.codex/auth.json" \
  "$HOME/.claude/settings.json" "$HOME/.claude.json"
do
  [ -e "$f" ] || continue
  rel="${f#"$HOME"/}"
  mkdir -p "$backup_dir/$(dirname "$rel")"
  cp -a "$f" "$backup_dir/$rel"
done
printf '已备份至: %s\n' "$backup_dir"
```

## 2. 安装系统基础工具

仅执行与当前系统匹配的分支。缺少 `sudo` 权限时，先请管理员安装系统包，Agent 继续完成无需 `sudo` 的用户态步骤。

### Ubuntu / Debian

```bash
sudo apt-get update
sudo apt-get install -y \
  ca-certificates curl wget git git-lfs openssh-client zsh jq ripgrep \
  tmux tree htop rsync vim python3 python3-pip python3-venv \
  build-essential pkg-config gzip unzip gnupg
```

安装 GitHub CLI（`gh`）：优先按 [GitHub CLI 官方 Linux 说明](https://github.com/cli/cli/blob/trunk/docs/install_linux.md) 从官方源或发行版仓库安装：

```bash
if ! command -v gh >/dev/null 2>&1; then
  sudo apt-get install -y gh || {
    sudo mkdir -p -m 755 /etc/apt/keyrings
    curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg \
      | sudo tee /etc/apt/keyrings/githubcli-archive-keyring.gpg >/dev/null
    sudo chmod go+r /etc/apt/keyrings/githubcli-archive-keyring.gpg
    printf 'deb [arch=%s signed-by=/etc/apt/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main\n' \
      "$(dpkg --print-architecture)" | sudo tee /etc/apt/sources.list.d/github-cli.list >/dev/null
    sudo apt-get update
    sudo apt-get install -y gh
  }
fi
```

### Fedora

```bash
sudo dnf install -y \
  ca-certificates curl wget git git-lfs gh openssh-clients zsh jq ripgrep \
  tmux tree htop rsync vim python3 python3-pip \
  gcc gcc-c++ make pkgconf-pkg-config gzip unzip
```

其他 Linux 发行版根据 `/etc/os-release` 选用对应官方包管理器，不套用 Ubuntu 仓库地址。

### macOS

先检查 Command Line Tools：

```bash
xcode-select -p
```

若未安装，执行 `xcode-select --install` 并等待用户完成系统弹窗安装。系统自带 `/bin/zsh` 可直接使用。

若未安装 Homebrew，按网络环境选择安装方式（参考 [Homebrew 官方](https://brew.sh/)）：

```bash
# 有代理 / 海外直连
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

> 无代理且无法直连 GitHub 时，先完成第 3 节代理配置再装 Homebrew，或使用国内镜像环境变量（如清华/中科大 Homebrew 镜像源）安装。

按安装器输出的实际路径加载 Homebrew（Apple Silicon 通常在 `/opt/homebrew`，Intel 在 `/usr/local`）：

```bash
if [ -x /opt/homebrew/bin/brew ]; then
  eval "$(/opt/homebrew/bin/brew shellenv)"
elif [ -x /usr/local/bin/brew ]; then
  eval "$(/usr/local/bin/brew shellenv)"
fi
brew install git git-lfs gh wget jq ripgrep tmux tree htop rsync python pkgconf
```

把 `brew shellenv` 幂等合并进 `~/.zprofile`（不重复追加）；严禁使用 `sudo brew install`。

## 3. 配置网络与代理持久化

按当前设备的 `NETWORK_MODE` 三选一执行，具体命令见 [代理软件与订阅配置](./Proxy.md)：

- **模式 A（部署订阅代理，推荐）**：macOS / Linux 桌面安装 Clash Verge Rev，Linux 服务器安装 Mihomo + `systemd --user`，导入用户订阅并验收节点可用。
- **模式 B（复用已有代理地址）**：直接使用 [Proxy.md 第 3 节](./Proxy.md#_3-连接终端、后台服务、magpie-与-docker) 将已有代理地址持久化到 `~/.config/life-note/proxy.env`（及 Linux 的 `~/.config/environment.d/`）。
- **模式 C（暂时无代理）**：跳过代理客户端安装，后续步骤中保持国内镜像（`NVM_NODEJS_ORG_MIRROR`、`npmmirror`、`UV_DEFAULT_INDEX`），把需要访问 GitHub/海外源的组件列入待办或改走可用镜像。

完成后返回本文第 4 节继续。

## 4. Git、SSH 与 GitHub CLI

### 4.1 Git 提交身份与全局忽略

先检查已有身份；不从系统用户名猜测姓名或邮箱：

```bash
git config --global --get user.name || true
git config --global --get user.email || true
```

缺失时再写入：

```bash
: "${GIT_USER_NAME:?先设置用户提供的 Git 姓名}"
: "${GIT_USER_EMAIL:?先设置用户提供的 Git 邮箱}"
git config --global user.name "$GIT_USER_NAME"
git config --global user.email "$GIT_USER_EMAIL"
git config --global init.defaultBranch main
git lfs install
```

配置全局忽略文件 `~/.gitignore_global`（避免本地 Agent 私有设置、系统缓存误提交进项目仓库）：

```bash
touch "$HOME/.gitignore_global"
for pattern in '**/.claude/settings.local.json' '.DS_Store' '*.swp'; do
  grep -qxF "$pattern" "$HOME/.gitignore_global" || printf '%s\n' "$pattern" >> "$HOME/.gitignore_global"
done
git config --global core.excludesfile "$HOME/.gitignore_global"
```

### 4.2 SSH 密钥与连接保活

尚无密钥时生成 `ed25519` 密钥（已存在时不覆盖，口令由用户交互输入）：

```bash
if [ ! -e "$HOME/.ssh/id_ed25519" ]; then
  ssh-keygen -t ed25519 -C "$GIT_USER_EMAIL"
fi
```

为长期使用补充基础 SSH 客户端保活与身份隔离配置（幂等写入 `~/.ssh/config`，不覆盖已有 Host 条目）：

```bash
mkdir -p "$HOME/.ssh"
chmod 700 "$HOME/.ssh"
touch "$HOME/.ssh/config"
chmod 600 "$HOME/.ssh/config"
if ! grep -q '# >>> life-note ssh >>>' "$HOME/.ssh/config"; then
  if [ "$(uname -s)" = "Darwin" ]; then
cat >> "$HOME/.ssh/config" <<'EOF_SSH_MAC'

# >>> life-note ssh >>>
Host *
  AddKeysToAgent yes
  UseKeychain yes
  IdentitiesOnly yes
  ServerAliveInterval 30
  ServerAliveCountMax 3
# <<< life-note ssh <<<
EOF_SSH_MAC
  else
cat >> "$HOME/.ssh/config" <<'EOF_SSH_LINUX'

# >>> life-note ssh >>>
Host *
  IdentitiesOnly yes
  ServerAliveInterval 30
  ServerAliveCountMax 3
# <<< life-note ssh <<<
EOF_SSH_LINUX
  fi
fi
```

将 `.pub` 公钥登记到目标 Git 服务，并用 `git ls-remote <仓库地址>` 验证访问。不要把私钥复制进仓库，也不要关闭主机密钥校验。

### 4.3 GitHub CLI 授权（按需）

如需频繁创建 Issue / PR 或托管 HTTPS Git 凭据，请用户交互完成 `gh` 登录：

```bash
gh auth status || gh auth login
gh auth setup-git
```

## 5. 配置 Zsh 配套环境与 Node.js / nvm / pnpm

执行 [Zsh 环境配置](./Zsh.md) 的第 1–13 节，完成整套环境：Zsh、Oh My Zsh、Powerlevel10k（仓库配套 `.p10k.zsh`）、补全与高亮插件、`fzf`、`zoxide`、Nerd Font、`~/.zshenv` 非交互 PATH 兜底，以及 `nvm`、Node.js LTS、`npm` 和 `pnpm`。

- 无代理环境安装 Node 时，提前导出 `export NVM_NODEJS_ORG_MIRROR="https://npmmirror.com/mirrors/node"`。
- 如第 0 节安装过临时 `~/.local/bootstrap-node`，先不要在 `nvm` 就绪前删除它（确保当前引导 Agent 进程不中断）；等第 6 节在 nvm 下装好正式版 CLI 并验证后再清理。

完成 Zsh 验收后，返回本文第 6 节。

## 6. 在 nvm 下正式安装 Codex 与 Claude Code

切换到 `nvm` 管理的默认 Node LTS，确认满足引擎版本要求后，统一通过 `npm` 安装双 CLI（无代理可附带 `--registry=https://registry.npmmirror.com`）：

```bash
export NVM_DIR="$HOME/.nvm"
[ -s "$NVM_DIR/nvm.sh" ] && . "$NVM_DIR/nvm.sh"
nvm use default

npm view @openai/codex version engines --json
npm view @anthropic-ai/claude-code version engines --json
npm install -g @openai/codex@latest @anthropic-ai/claude-code@latest
command -v codex && codex --version
command -v claude && claude --version
npm ls -g --depth=0
```

两条包名来自 [OpenAI Codex CLI 官方文档](https://developers.openai.com/codex/cli/) 与 [Claude Code npm 安装文档](https://code.claude.com/docs/en/setup#install-with-npm)。安装保留默认 optional dependencies，不加 `--omit=optional`，也不使用 `sudo npm install -g`。

确认 `command -v codex` 与 `command -v claude` 均指向 `~/.nvm/versions/node/...`（而非 `~/.local/bootstrap-node`、系统 Node 或旧 Homebrew 副本）后，清理第 0 节创建的临时 Node 目录：

```bash
if [ -d "$HOME/.local/bootstrap-node" ]; then
  rm -rf "$HOME/.local/bootstrap-node"
fi
```

> 以后通过 `nvm` 升级 Node 主版本时，需要在新版本下重新安装这两个全局包。如果当前正在运行由第 0 节启动的 Agent，清理目录不会影响已驻留内存的会话；重开终端后会直接启用 nvm 下的正式版。

## 7. Python / `uv`、Docker 与可选 Go

### 7.1 Python 3 与 `uv`

系统 Python 与 `venv` 作为基础保底，同时安装现代 Python 包/虚拟环境工具 `uv`（速度远快于原生 pip，支持独立管理 Python 版本）：

```bash
python3 --version
python3 -m pip --version

if ! command -v uv >/dev/null 2>&1; then
  curl -LsSf https://astral.sh/uv/install.sh | sh
fi
"$HOME/.local/bin/uv" --version
```

> 无代理无法访问 `astral.sh` 时，可用系统 Python 临时装 `pip install --user -i https://pypi.tuna.tsinghua.edu.cn/simple uv`（或在项目内直接用 `python3 -m venv .venv`）。无代理使用 `uv` 时可配置 `export UV_DEFAULT_INDEX="https://pypi.tuna.tsinghua.edu.cn/simple"`。

项目内推荐使用隔离虚拟环境（`uv venv` 或 `python3 -m venv .venv`），把 `.venv/` 写入项目 `.gitignore`，绝不使用 `sudo pip` 修改系统 Python。

### 7.2 Docker 与 Compose（按需）

已有 Docker、Podman 或 containerd 时先确认用途，不自动卸载已有运行时。

#### Ubuntu / Debian：Docker Engine

在 Bash 中执行：

```bash
. /etc/os-release
case "$ID" in
  ubuntu) docker_distro=ubuntu; docker_codename="${UBUNTU_CODENAME:-$VERSION_CODENAME}" ;;
  debian) docker_distro=debian; docker_codename="$VERSION_CODENAME" ;;
  *) printf '%s\n' '请使用当前发行版的 Docker 官方安装文档'; exit 1 ;;
esac
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL "https://download.docker.com/linux/$docker_distro/gpg" \
  -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
sudo tee /etc/apt/sources.list.d/docker.sources > /dev/null <<EOF_DOCKER
Types: deb
URIs: https://download.docker.com/linux/$docker_distro
Suites: $docker_codename
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
EOF_DOCKER
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io \
  docker-buildx-plugin docker-compose-plugin
sudo systemctl enable --now docker
```

#### Fedora：Docker Engine

```bash
sudo curl -fsSL https://download.docker.com/linux/fedora/docker-ce.repo \
  -o /etc/yum.repos.d/docker-ce.repo
sudo dnf install -y docker-ce docker-ce-cli containerd.io \
  docker-buildx-plugin docker-compose-plugin
sudo systemctl enable --now docker
```

Linux 安装后先按 [Proxy.md 的 Linux Docker 代理配置](./Proxy.md#linux-docker-engine) 设置服务代理，再执行 `sudo docker compose version` 与 `sudo docker run --rm hello-world`。默认通过 `sudo docker` 使用；若需免 sudo 再按 [Linux post-install](https://docs.docker.com/engine/install/linux-postinstall/) 加入 `docker` 组，绝不放宽 socket 权限。

#### macOS：Docker Desktop

```bash
brew install --cask docker-desktop
open -a Docker
```

首次启动需用户完成图形引导，再按 [macOS Docker Desktop 代理配置](./Proxy.md#macos-docker-desktop) 启用系统代理，就绪后执行：

```bash
docker version
docker compose version
docker run --rm hello-world
```

### 7.3 Go 工具链（可选，按需安装）

仅当该设备需要开发或编译 Go 项目时执行；不作为默认必装项：

- **macOS**：`brew install go`
- **Linux**：从 [Go 官方下载页](https://go.dev/dl/)（无代理可用 `https://golang.google.cn/dl/`）下载当前架构 tarball 解压至 `~/.local/go`，软链 `go` / `gofmt` 到 `~/.local/bin/`，并按需配置 `go env -w GOPROXY=https://goproxy.cn,direct`。

## 8. 持久化运行配置（Linux 服务器 vs macOS）

新设备要长期稳定使用，除了把软件装上，还必须保证 **SSH 断连不丢会话、退出登录后台服务不死、非交互命令 PATH 不丢、重启后核心服务自启**。按当前平台执行对应分支：

### 8.1 Linux 持久服务器

1. **开启用户级 `linger`**（关键：没有 `linger`，退出 SSH 后 `systemd --user` 下的 Mihomo、Magpie 等服务会被系统自动杀掉）：

```bash
sudo loginctl enable-linger "$USER"
loginctl show-user "$USER" -p Linger
```

期望输出 `Linger=yes`。

2. **让 `systemd --user` 后台服务继承代理与用户 PATH**：若配置了代理，确认已完成 [Proxy.md 中的 environment.d 配置](./Proxy.md#linux-systemd-用户服务环境变量)，并执行 `systemctl --user daemon-reload`。
3. **非交互 Shell 的基础 PATH**：确认 `~/.zshenv`（由 [Zsh.md](./Zsh.md) 维护）已把 `$HOME/.local/bin` 与 `$NVM_DIR/current/bin` 写入 PATH，避免通过 `ssh host 'command'` 或后台任务找不到工具。
4. **`tmux` 长会话持久化基础配置**：幂等创建轻量 `~/.tmux.conf`（开启鼠标滚动、256 色与大历史缓冲），长任务和远程 Agent 会话统一放在 `tmux new -s work` 中运行：

```bash
if [ ! -e "$HOME/.tmux.conf" ]; then
cat > "$HOME/.tmux.conf" <<'EOF_TMUX'
set -g mouse on
set -g history-limit 50000
set -g default-terminal "screen-256color"
set -sg escape-time 10
EOF_TMUX
fi
```

### 8.2 macOS 持久工作站

1. **登录与非登录 Shell 同步**：确认 `~/.zprofile` 含 `brew shellenv` 且 `~/.zshrc` 加载了 `~/.config/life-note/proxy.env` 与 `nvm`、`fzf`、`zoxide`。
2. **SSH 密钥持久化到 Keychain**：将已有私钥登记到 macOS 钥匙串（避免重启后反复输入口令）：

```bash
[ -f "$HOME/.ssh/id_ed25519" ] && ssh-add --apple-use-keychain "$HOME/.ssh/id_ed25519"
```

3. **常驻服务与防休眠**：
   - Clash Verge Rev 开启“开机自启”与“系统代理”。
   - Magpie 通过 `magpie daemon install --web` 注册到用户级 `launchd`，开机自动拉起。
   - 长期执行后台任务或作为远程主机时，临时防休眠用 `caffeinate -dimsu`，或在「系统设置 → 电池 / 能源」中按需关闭接通电源时的自动休眠。

## 9. 安装并接入 Magpie

### 9.1 官方程序与后台服务

这里的 Magpie 是 [yetone/magpie](https://github.com/yetone/magpie)，统一管理 Codex 与 Claude Code 模型的本地网关。使用官方二进制，不需要自行编译。

```bash
# 默认构建：macOS / Linux 桌面
curl -fsSL https://usemagpie.ai/install.sh | sh
```

无图形界面的 Linux 服务器用终端构建**代替**上一条：

```bash
curl -fsSL https://usemagpie.ai/install.sh | sh -s -- --tui
```

按安装器提示确认 PATH 后启动常驻守护进程：

```bash
magpie --version
magpie daemon install --web
magpie daemon start
magpie daemon status
curl --noproxy '*' -fsS http://127.0.0.1:3425/
```

安装完成后，先按 [Proxy.md 的 Magpie 后台服务配置](./Proxy.md#magpie-后台服务) 设置本机代理，再配置 provider。网关默认 `127.0.0.1:3425`，Web 默认 `3430`；使用 `magpie daemon status` 打印的实际登录链接，不将带 key 的 URL 写入仓库或报告。

### 9.2 选择 Provider 来源

以下三种路径按实际场景三选一，恢复已有配置后无需重复添加相同 provider：

- **路径 A：新建本机配置（默认）**。打开 `magpie daemon status` 打印的 Web 登录链接，在 Providers 页面添加 API Key、内部 Relay 或订阅。命令行添加 DeepSeek preset 示例（静默读取密钥，不落入历史）：

```bash
if [ -z "${DEEPSEEK_API_KEY:-}" ]; then
  printf 'DeepSeek API key: ' >&2
  stty -echo; IFS= read -r DEEPSEEK_API_KEY; stty echo; printf '\n' >&2
fi
: "${DEEPSEEK_API_KEY:?需要有效的 DeepSeek API key}"
magpie provider add deepseek "$DEEPSEEK_API_KEY"
unset DEEPSEEK_API_KEY
```

内部或第三方 Relay 需先确认基础地址、协议（OpenAI Chat Completions / Responses / Anthropic Messages）、认证头和模型发现地址，已确认 OpenAI 兼容时参考：

```bash
: "${RELAY_BASE_URL:?提供包含实际 API 前缀的 Relay 地址}"
: "${RELAY_API_KEY:?提供 Relay API key}"
magpie provider add relay "url=$RELAY_BASE_URL" "key=$RELAY_API_KEY"
unset RELAY_API_KEY
```

共享设备优先在 Web 界面输入凭据（避免 CLI 参数短暂出现在进程列表）。重复修改用 `magpie provider set <现有id> ...`。如需 Factory 订阅，安装社区插件后由用户登录：

```bash
magpie plugin add @magpie-community/opencode-factory-auth
magpie plugin login factory
```

ChatGPT / Claude 订阅可在 Magpie 内添加，或分别完成 `codex login`、`claude` 官方登录后由 Magpie 发现。

- **路径 B：恢复旧设备的 Magpie 加密备份**。在旧设备导出 Backup 并通过安全渠道传到新机，保留本机 agent 文件：

```bash
: "${MAGPIE_BACKUP:?提供本机已安全接收的 Magpie 备份路径}"
magpie restore --no-agents --no-library "$MAGPIE_BACKUP"
magpie daemon restart
```

由用户输入备份口令，恢复后检查插件与订阅登录状态。绝不整目录覆盖旧设备的 `HOME`、`.codex` 或 `.claude`。

- **路径 C：复用已有远端 Magpie 网关**。远端只监听回环时通过 SSH 转发：

```bash
: "${MAGPIE_SSH_TARGET:?提供 user@host}"
ssh -N -o ExitOnForwardFailure=yes \
  -L 127.0.0.1:13425:127.0.0.1:3425 "$MAGPIE_SSH_TARGET"
```

在另一个终端用远端网关调用凭据添加为本机 provider：

```bash
: "${MAGPIE_GATEWAY_KEY:?通过安全渠道提供远端网关调用凭据}"
magpie provider add remote-magpie \
  url=http://127.0.0.1:13425/v1 "key=$MAGPIE_GATEWAY_KEY"
unset MAGPIE_GATEWAY_KEY
```

### 9.3 绑定双 CLI 默认模型并清理冷启动残留

查看当前可用模型并绑定：

```bash
magpie models codex
magpie models claude
```

```bash
: "${CODEX_MODEL_ID:?从 magpie models codex 中选择完整模型 ID}"
: "${CLAUDE_MODEL_ID:?从 magpie models claude 中选择完整模型 ID}"
magpie codex "$CODEX_MODEL_ID"
magpie claude "$CLAUDE_MODEL_ID"
magpie codex
magpie claude
```

**清理第 0 节冷启动直连残留（关键）**：

- 检查当前终端和 Shell 配置文件，移除第 0 节临时导出的 `ANTHROPIC_BASE_URL`、`ANTHROPIC_AUTH_TOKEN`、`ANTHROPIC_API_KEY`、`ANTHROPIC_MODEL`、`ANTHROPIC_DEFAULT_*_MODEL`、`OPENAI_API_KEY`、`BOOTSTRAP_OPENAI_API_KEY` 等环境变量，避免覆盖 Magpie 写入的配置。
- 如果第 0 节方式 B2 创建过 `[model_providers.bootstrap]`，确认 `magpie codex` 生效后可清理不再需要的临时段落。
- 已打开的 Agent 会话需重开终端才会读取新配置。

如需自定义模型显示名（provider 在前）：

```bash
magpie model name "$CODEX_MODEL_ID" 'provider · 模型显示名'
magpie model suffix codex own
magpie model suffix claude own
```

## 10. 验收与交接

先分别完成 [代理验收](./Proxy.md#_4-验收与交接) 与 [Zsh 验收](./Zsh.md#_13-验证)，再在新开的登录 Zsh 中统一核对版本、PATH 与持久化状态：

```bash
zsh -lic 'zsh --version; fzf --version; zoxide --version; git --version; gh --version | head -n 1; tmux -V; python3 --version; uv --version; node --version; npm --version; pnpm --version; codex --version; claude --version; magpie --version'
test ! -d "$HOME/.local/bootstrap-node" && echo "bootstrap-node 已清理"
if [ "$(uname -s)" = "Linux" ]; then
  loginctl show-user "$USER" -p Linger
fi
venv_check_dir="$(mktemp -d)"
python3 -m venv "$venv_check_dir"
"$venv_check_dir/bin/python" -m pip --version
rm -rf "$venv_check_dir"
magpie daemon status
curl --noproxy '*' -fsS http://127.0.0.1:3425/
```

Docker 验收：Linux 执行 `sudo docker info`、`sudo docker compose version`、`sudo docker run --rm hello-world`；macOS 执行不带 `sudo` 的对应命令。

最后在临时空目录中用两个 CLI 分别发起一次最小真实请求，确认**实际生成回复**：

```bash
smoke_dir="$(mktemp -d)"
codex exec --skip-git-repo-check -C "$smoke_dir" '只回复 OK，不调用工具，也不修改文件。'
(cd "$smoke_dir" && claude -p '只回复 OK，不调用工具，也不修改文件。' --max-turns 1)
rm -rf "$smoke_dir"
```

在 Magpie 中核对两次请求走了预期 provider / 模型。任何连接失败、认证缺失、配额不足都必须作为未完成项报告。

Agent 最终交接报告只包含：

- 系统、架构与设备定位（macOS 工作站 / Linux 服务器）
- 各核心工具版本与实际路径（确认无临时 `bootstrap-node` 残留）
- 配置变更清单与仓库外备份目录路径
- 代理模式、订阅更新状态与后台服务代理继承结果
- Zsh、终端字体与持久化底座验收结果（含 Linux `Linger=yes` 或 macOS `launchd` / Keychain）
- Docker（及可选 Go）就绪状态
- Magpie 运行方式、两个默认模型 ID 与双 CLI 最小冒烟调用结果
- 仍需用户人工处理的待办项（如浏览器登录、订阅导入、公钥登记等）

报告**严禁**包含任何 API Key、Token、订阅链接、备份口令或带 key 的 Web URL。

## 11. 更新与回退

同一 nvm Node 版本下更新两个 CLI 与 Magpie：

```bash
npm install -g @openai/codex@latest @anthropic-ai/claude-code@latest
magpie update
```

更新后重跑第 10 节关键验收。需要锁定版本时用 `包名@版本号`，升级前记录当前可用版本。

撤销某个 Agent 的 Magpie 接入：

```bash
magpie codex default
magpie claude default
```

确认 Agent 恢复正常后再决定是否 `magpie daemon stop`。从第 1.5 节备份恢复时只还原对应字段，不用旧备份整文件覆盖后来新增的配置，不删除 Docker volume、SSH 密钥或用户项目目录。

安装命令与包版本要求于 2026-12-02 核对；在新设备执行时以各软件当前官方文档与实际帮助为准。
