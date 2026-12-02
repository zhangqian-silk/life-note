# 新设备开发环境配置（Linux / macOS）

> 目标：在全新 macOS 电脑或 Linux 服务器上，先由人工用 3 分钟跑起第一个引导 Agent（支持无代理直连或已有代理），再把本文交给 Agent，按「4 层分工 + `mise` 统一收口 + 原生二进制 AI CLI」完成整套持久化开发环境的安装、接入与验收。Windows 原生环境见 [Windows 专区](./windows/index.md)。

文档分为两段：

- **第 0 节（给人直接复制执行）**：纯净电脑冷启动——配置代理环境变量（可选）、有代理原生安装或无代理镜像安装 Claude Code / Codex、API Key 直连启动、复制交接指令。
- **第 1–11 节（给 Agent 读取并执行）**：面向 Agent 的幂等初始化协议，区分 **macOS 持久工作站** 与 **Linux 持久服务器**，用 `mise` 统一管理运行时与跨平台开发 CLI，用原生二进制维护 Claude Code / Codex，避免版本漂移与 npm/Node 耦合。

## 0. 纯净新机冷启动（人工直接复制执行）

拿到一台全新的 macOS 或 Linux 服务器时，本机还没有任何 Agent、Homebrew 或 `mise`。按下面 4 步顺序复制执行即可拉起引导 Agent；以下所有命令在 macOS 默认 `zsh` 和 Linux 默认 `bash` 中均可直接运行。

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

### 0.2 安装引导 Agent（二选一路径）

#### 路径 1：已有代理或海外直连（最省事，原生二进制，无需 Node/npm）

直接安装官方原生版 Claude Code（自动更新、单二进制，不依赖 Node.js）：

```bash
curl -fsSL https://claude.ai/install.sh | bash
export PATH="$HOME/.local/bin:$PATH"
claude --version
```

> 如果在 macOS 上已有 Homebrew 且更偏好 Codex，也可直接执行 `brew install --cask codex` 或 `brew install --cask claude-code`。

#### 路径 2：无代理 / 国内纯净新机（免代理镜像兜底）

无代理时 `claude.ai` 与 GitHub Releases 通常不可直连，但 `npmmirror` 可无代理高速访问。下面直接下载当前平台的 Node 24 LTS 到 `~/.local/bootstrap-node`（无需 `sudo`、无需 Homebrew、无需 GitHub），再通过国内镜像安装引导 Agent：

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

# 选项 B：安装 Codex CLI（有 Responses API 兼容中转时可选）
npm install -g --registry="$NPM_BOOTSTRAP_REGISTRY" @openai/codex@latest
codex --version
```

> `~/.local/bootstrap-node` 仅作冷启动兜底；后续 Agent 打通代理并完成 `mise` 与原生二进制安装后，会在第 6 节统一清理该临时目录，避免双份安装冲突。

### 0.3 通过 API Key 启动引导 Agent

为避免明文密钥落入 Shell 历史，下面采用无回显交互输入；后续接入 Magpie 时再统一清理临时直连变量。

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

Codex CLI 默认走 OpenAI Responses 协议（`wire_api = "responses"`）。如有国内可直连且支持 Responses API 的网关，写入临时 provider 配置后启动（如只有 Anthropic 兼容或纯 Chat Completions 接口，请使用方式 A1）：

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
  （或仓库原文 launch/Environment.md、launch/Proxy.md、launch/Zsh.md 与 launch/config/mise.toml；若已 clone life-note 仓库则直接读本地文件）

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

### 1.1 四层统一维护架构（避免工具来源碎片化）

跨 macOS 与 Linux 服务器长期维护的核心原则是**按生命周期分层收口**，而不是把所有工具塞进 npm 或维护十几套零散脚本：

|维护层|职责范围|统一工具|日常升级方式|
|---|---|---|---|
|**第 1 层：OS 底座与 GUI**|系统基础包、编译链、`zsh`、`git`、`tmux`、Docker、字体、桌面代理客户端|Linux 用 `apt`/`dnf`；macOS 用 Homebrew|系统包升级 / `brew upgrade`|
|**第 2 层：运行时与跨平台 CLI**|`node`、`pnpm`、`python`、`uv`、`fzf`、`zoxide`、`ripgrep`、`jq`、`gh`、**`codex`（原生二进制）**、按需 `go`|**`mise`**（统一由 `launch/config/mise.toml` 声明）|**`mise up`** 一条命令统一升级|
|**第 3 层：热更新 / 守护进程组件**|**Claude Code（官方原生安装器）**、**Magpie**、Mihomo / Clash Verge Rev、Oh My Zsh / P10k|保留各自官方安装器与守护进程|Claude 自动更新、`magpie update`、`omz update`|
|**第 4 层：个人配置与持久化底座**|`.zshrc`、`.zshenv`、`.p10k.zsh`、`.gitconfig`、`.tmux.conf`、`mise.toml`；Linux `linger`/`environment.d`；macOS `launchd`/Keychain|仓库 `launch/config/`（多机进阶可选 `chezmoi`）|仓库同步或 `chezmoi update`|

### 1.2 执行阶段与依赖顺序

1. **Phase 1（探测与备份）**：识别 OS / 架构 / 权限 / 网络 / 已有工具与第 0 节临时 bootstrap 状态，仓库外备份旧配置。
2. **Phase 2（OS 底座工具）**：按平台安装系统级基础包（不含已交由 `mise` 管理的跨平台 CLI）。
3. **Phase 3（网络与代理持久化）**：按当前网络策略执行 [代理软件与订阅配置](./Proxy.md)，确保后续 `mise` 与原生二进制安装顺畅。
4. **Phase 4（Git、SSH 与全局忽略）**：配置提交身份、`~/.gitignore_global`、SSH `ed25519` 密钥与保活/Keychain。
5. **Phase 5（`mise` 统一工具链 + Zsh 环境）**：安装 `mise`、应用 `launch/config/mise.toml` 一键拉齐运行时与跨平台 CLI（含 Codex 原生二进制），随后执行 [Zsh 环境配置](./Zsh.md) 第 1–12 节。
6. **Phase 6（正式安装原生版 Claude Code 并清理冷启动残留）**：安装官方原生版 Claude Code，确认双 CLI 来源唯一且无冲突后清理 `~/.local/bootstrap-node`，并按需完成 `gh auth`。
7. **Phase 7（Docker 与可选 Go）**：安装容器运行时；如需 Go，在 `~/.config/mise/config.toml` 中启用 `go = "latest"` 执行 `mise install`。
8. **Phase 8（持久化运行配置）**：落盘 Linux `linger` + `environment.d` + `tmux` 或 macOS `launchd` + Keychain + 防休眠指引。
9. **Phase 9（Magpie 网关与模型切换）**：安装并启动 Magpie，接入 provider，绑定双 CLI 默认模型并清理第 0 节临时直连变量。
10. **Phase 10（端到端验收与交接）**：执行 `mise doctor`、版本/路径唯一性、持久化状态与双 Agent 真实对话冒烟测试，输出脱敏交接报告。

### 1.3 强制约束（红线）

- **逐节执行并验证**：命令失败先查明根因再继续，严禁把多个章节拼成一个大脚本盲跑。
- **每个工具只保留单一安装来源**：特别是 `claude` 和 `codex`，切换为原生二进制后必须清理第 0 节临时 npm 副本，避免 `PATH` 冲突。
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
|可选组件开关（Docker、Go、Magpie 模式）|按设备用途按需启用|默认 Docker=是、Go=按需、Magpie=本机新建|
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
for tool in zsh git git-lfs ssh curl wget tmux tree htop rsync mise node pnpm python3 uv fzf zoxide rg jq gh go docker codex claude magpie; do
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
  "$HOME/.config/mise/config.toml" \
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

## 2. 安装 OS 底座工具（第 1 层）

仅执行与当前系统匹配的分支。本节只装操作系统底座、Shell、编译链与基础运维工具；跨平台开发 CLI（`fzf`、`zoxide`、`ripgrep`、`jq`、`gh`、`uv`、`pnpm`、`codex`）统一交给第 5 节的 `mise` 管理。缺少 `sudo` 时先请管理员完成系统包安装。

### Ubuntu / Debian

```bash
sudo apt-get update
sudo apt-get install -y \
  ca-certificates curl wget git git-lfs openssh-client zsh \
  tmux tree htop rsync vim python3 python3-venv \
  build-essential pkg-config gzip unzip gnupg
```

### Fedora

```bash
sudo dnf install -y \
  ca-certificates curl wget git git-lfs openssh-clients zsh \
  tmux tree htop rsync vim python3 \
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
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

> 无代理且无法直连 GitHub 时，先完成第 3 节代理配置再装 Homebrew，或使用国内镜像安装源。

按安装器输出的实际路径加载 Homebrew（Apple Silicon 通常在 `/opt/homebrew`，Intel 在 `/usr/local`）：

```bash
if [ -x /opt/homebrew/bin/brew ]; then
  eval "$(/opt/homebrew/bin/brew shellenv)"
elif [ -x /usr/local/bin/brew ]; then
  eval "$(/usr/local/bin/brew shellenv)"
fi
brew install git git-lfs wget tmux tree htop rsync pkgconf
```

把 `brew shellenv` 幂等合并进 `~/.zprofile`（不重复追加）；严禁使用 `sudo brew install`。

## 3. 配置网络与代理持久化

按当前设备的 `NETWORK_MODE` 三选一执行，具体命令见 [代理软件与订阅配置](./Proxy.md)：

- **模式 A（部署订阅代理，推荐）**：macOS / Linux 桌面安装 Clash Verge Rev，Linux 服务器安装 Mihomo + `systemd --user`，导入用户订阅并验收节点可用。
- **模式 B（复用已有代理地址）**：直接使用 [Proxy.md 第 3 节](./Proxy.md#_3-连接终端、后台服务、magpie-与-docker) 将已有代理地址持久化到 `~/.config/life-note/proxy.env`（及 Linux 的 `~/.config/environment.d/`）。
- **模式 C（暂时无代理）**：跳过代理客户端安装，后续在 `mise`、Node、`uv` 步骤中显式启用国内镜像变量，把强依赖 GitHub Releases 的工具列入待办或等打通代理后补装。

完成后返回本文第 4 节继续。

## 4. Git、SSH 与全局忽略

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

## 5. 安装 `mise` 统一工具链与 Zsh 环境（第 2 层）

### 5.1 安装 `mise` 并应用统一清单

按 [mise 官方文档](https://mise.jdx.dev/getting-started.html) 安装用户级单二进制（无需 `sudo`）：

```bash
if ! command -v mise >/dev/null 2>&1 && [ ! -x "$HOME/.local/bin/mise" ]; then
  curl -fsSL https://mise.run | sh
fi
export PATH="$HOME/.local/bin:$HOME/.local/share/mise/shims:$PATH"
mise --version
```

> 已有 Homebrew 的 macOS 也可使用 `brew install mise`；二选一，避免同一设备装两份 `mise`。

将本仓库的 `launch/config/mise.toml` 写入或合并到 `~/.config/mise/config.toml`（已有配置时只补充缺失的工具项，不覆盖用户自定义版本）：

```bash
mkdir -p "$HOME/.config/mise"
if [ ! -e "$HOME/.config/mise/config.toml" ]; then
  cp launch/config/mise.toml "$HOME/.config/mise/config.toml"
fi
```

> 无代理模式下可先导出 `export MISE_NODE_MIRROR_URL="https://npmmirror.com/mirrors/node/"`、`export npm_config_registry="https://registry.npmmirror.com"` 和 `export UV_DEFAULT_INDEX="https://pypi.tuna.tsinghua.edu.cn/simple"`，再优先安装 Node/Python 生态工具。

一键安装清单中的所有运行时与跨平台 CLI（`node`、`pnpm`、`python`、`uv`、`fzf`、`zoxide`、`ripgrep`、`jq`、`gh`、`codex` 原生二进制）：

```bash
mise install
mise ls
```

验证关键工具已由 `mise` 托管：

```bash
node -v && pnpm -v && python3 --version && uv --version
fzf --version && zoxide --version && rg --version | head -n 1 && jq --version && gh --version | head -n 1
codex --version
```

### 5.2 配置 Zsh 配套环境

执行 [Zsh 环境配置](./Zsh.md) 的第 1–12 节，完成 Zsh、Oh My Zsh、Powerlevel10k（仓库配套 `.p10k.zsh`）、插件、`mise activate zsh`、`fzf` 与 `zoxide` 集成、`~/.zshenv`（含 `mise/shims`）和 Nerd Font 配置。

验收通过后返回本文第 6 节。

## 6. 正式安装原生版 Claude Code、授权 `gh` 并清理冷启动残留

### 6.1 安装官方原生版 Claude Code（不依赖 npm）

正式环境优先采用 [Claude Code 官方原生安装器](https://code.claude.com/docs/en/setup)（独立二进制，不绑定 Node 版本，支持后台自动更新）：

```bash
curl -fsSL https://claude.ai/install.sh | bash
export PATH="$HOME/.local/bin:$PATH"
claude --version
claude doctor
```

- macOS 如更偏好 Homebrew 统一管理桌面与应用，也可用 `brew install --cask claude-code` 替代上一条（二选一，不同时安装）。
- 如果当前设备处于**纯无代理环境**导致无法直连 `claude.ai`，可暂时用 `mise use -g "npm:@anthropic-ai/claude-code@latest"`（配合 `npm_config_registry=https://registry.npmmirror.com`）过渡，待代理就绪后再切换回原生安装器并执行 `mise unuse -g "npm:@anthropic-ai/claude-code"`。

### 6.2 核验双 CLI 来源唯一并清理第 0 节临时目录

确保 `codex`（来自 `mise` / 原生二进制）与 `claude`（来自 `~/.local/bin/claude` 官方原生二进制）不再指向 `~/.local/bootstrap-node` 或旧的全局 npm 副本：

```bash
which -a codex || true
which -a claude || true
```

确认正式版均可用后，移除第 0 节冷启动创建的临时 Node 目录：

```bash
if [ -d "$HOME/.local/bootstrap-node" ]; then
  rm -rf "$HOME/.local/bootstrap-node"
fi
```

> 若当前正运行由第 0 节启动的引导 Agent，删除目录不会中断当前已驻留内存的进程；重开终端后会直接启用正式原生版。

### 6.3 GitHub CLI 授权（按需）

`gh` 已在第 5 节随 `mise` 安装完成。如需创建 Issue / PR 或托管 HTTPS Git 凭据，请用户交互登录：

```bash
gh auth status || gh auth login
gh auth setup-git
```

## 7. Docker 与可选语言运行时

Python 3 与 `uv` 已在第 5 节由 `mise` 统一安装（项目内推荐用 `uv venv` 或 `python3 -m venv .venv`，将 `.venv/` 加入 `.gitignore`，不要用 `sudo pip` 修改系统 Python）。

### 7.1 Docker 与 Compose（按需）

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

### 7.2 Go 工具链（可选，按需启用）

无需手工下载压缩包，直接通过 `mise` 启用即可：

```bash
mise use -g go@latest
go version
```

国内/无代理开发 Go 项目时可补充 `go env -w GOPROXY=https://goproxy.cn,direct`。

## 8. 持久化运行配置（Linux 服务器 vs macOS）

新设备要长期稳定使用，必须保证 **SSH 断连不丢会话、退出登录后台服务不死、非交互命令 PATH 不丢、重启后核心服务自启、多机配置可复现**。

### 8.1 Linux 持久服务器

1. **开启用户级 `linger`**（关键：否则退出 SSH 后 `systemd --user` 下的 Mihomo、Magpie 等常驻服务会被系统回收）：

```bash
sudo loginctl enable-linger "$USER"
loginctl show-user "$USER" -p Linger
```

期望输出 `Linger=yes`。

2. **让 `systemd --user` 后台服务继承代理**：如启用了代理，确认已完成 [Proxy.md 中的 environment.d 配置](./Proxy.md#linux-systemd-用户服务环境变量) 并重载用户级 systemd。
3. **非交互 Shell 的基础 PATH**：确认 `~/.zshenv`（由 [Zsh.md](./Zsh.md) 维护）已加入 `$HOME/.local/bin` 与 `$HOME/.local/share/mise/shims`，确保 `ssh host 'command'` 和后台任务能直接调用所有 `mise` 托管工具与原生 CLI。
4. **`tmux` 长会话持久化配置**：幂等创建轻量 `~/.tmux.conf`，远程长任务和 Agent 会话统一运行在 `tmux new -s work` 中：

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

1. **登录与非登录 Shell 同步**：确认 `~/.zprofile` 含 `brew shellenv`，`~/.zshenv` 含 `mise/shims`，`~/.zshrc` 激活了 `mise`、`fzf`、`zoxide` 与代理文件。
2. **SSH 密钥持久化到 Keychain**：

```bash
[ -f "$HOME/.ssh/id_ed25519" ] && ssh-add --apple-use-keychain "$HOME/.ssh/id_ed25519"
```

3. **常驻服务与防休眠**：
   - Clash Verge Rev 开启“开机自启”与“系统代理”。
   - Magpie 通过 `magpie daemon install --web` 注册到用户级 `launchd`。
   - 长时间运行后台任务时用 `caffeinate -dimsu` 防止自动休眠。

### 8.3 多机配置同步建议（第 4 层）

- **轻量方案（默认）**：以本仓库 `launch/config/`（`mise.toml`、`p10k.zsh.part-*`）作为唯一基线，跨机同步时拉取最新仓库并由 Agent 幂等合并。
- **进阶方案**：拥有 3 台以上长期设备时，可通过 `mise use -g chezmoi` 引入 `chezmoi` 管理整套 dotfiles（支持 Mac/Linux 模板分流且自动隔离凭据）。

## 9. 安装并接入 Magpie

### 9.1 官方程序与后台服务

这里的 Magpie 是 [yetone/magpie](https://github.com/yetone/magpie)，统一管理 Codex 与 Claude Code 模型的本地网关。使用官方二进制，无需自行编译。

```bash
# 默认构建：macOS / Linux 桌面
curl -fsSL https://usemagpie.ai/install.sh | sh
```

无图形界面的 Linux 服务器用终端构建**代替**上一条：

```bash
curl -fsSL https://usemagpie.ai/install.sh | sh -s -- --tui
```

启动常驻守护进程：

```bash
magpie --version
magpie daemon install --web
magpie daemon start
magpie daemon status
curl --noproxy '*' -fsS http://127.0.0.1:3425/
```

安装后先按 [Proxy.md 的 Magpie 后台服务配置](./Proxy.md#magpie-后台服务) 设置本机代理，再配置 provider。网关默认 `127.0.0.1:3425`，Web 默认 `3430`；使用 `magpie daemon status` 打印的实际登录链接，绝不将带 key 的 URL 写入仓库或报告。

### 9.2 选择 Provider 来源

以下三种路径三选一，恢复已有配置后无需重复添加相同 provider：

- **路径 A：新建本机配置（默认）**。打开 `magpie daemon status` 打印的 Web 登录链接，在 Providers 页面添加 API Key、内部 Relay 或订阅。命令行静默添加 DeepSeek preset 示例：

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

共享设备优先在 Web 界面输入凭据。重复修改用 `magpie provider set <现有id> ...`。如需 Factory 订阅：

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
- 如果第 0 节方式 B2 创建过 `[model_providers.bootstrap]`，确认 `magpie codex` 生效后移除临时段落。
- 已打开的 Agent 会话需重开终端才会读取新配置。

如需自定义模型显示名（provider 在前）：

```bash
magpie model name "$CODEX_MODEL_ID" 'provider · 模型显示名'
magpie model suffix codex own
magpie model suffix claude own
```

## 10. 验收与交接

先分别完成 [代理验收](./Proxy.md#_4-验收与交接) 与 [Zsh 验收](./Zsh.md#_11-验证)，再在新开的登录 Zsh 中统一核对 `mise`、版本、路径唯一性与持久化状态：

```bash
zsh -lic 'mise doctor; mise ls; zsh --version; git --version; tmux -V; gh --version | head -n 1; fzf --version; zoxide --version; rg --version | head -n 1; jq --version; python3 --version; uv --version; node --version; pnpm --version; codex --version; claude --version; magpie --version'
zsh -lic 'which -a codex; which -a claude'
test ! -d "$HOME/.local/bootstrap-node" && echo "bootstrap-node 已清理"
if [ "$(uname -s)" = "Linux" ]; then
  loginctl show-user "$USER" -p Linger
fi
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
- `mise ls` 汇总与核心工具实际路径（确认 `claude`/`codex` 来源唯一且无 `bootstrap-node` 残留）
- 配置变更清单与仓库外备份目录路径
- 代理模式、订阅更新状态与后台服务代理继承结果
- Zsh、终端字体与持久化底座验收结果（含 Linux `Linger=yes` 或 macOS `launchd` / Keychain）
- Docker（及可选 Go）就绪状态
- Magpie 运行方式、两个默认模型 ID 与双 CLI 最小冒烟调用结果
- 仍需用户人工处理的待办项（如浏览器登录、订阅导入、公钥登记等）

报告**严禁**包含任何 API Key、Token、订阅链接、备份口令或带 key 的 Web URL。

## 11. 日常统一维护与回退

采用 4 层收口架构后，日常升级只需要下面 4 条命令即可覆盖全部组件：

```bash
# 1. 一键升级所有运行时与跨平台 CLI（含 node、pnpm、python、uv、fzf、zoxide、rg、jq、gh、codex）
mise self-update && mise up

# 2. 检查原生版 Claude Code 状态（原生版自动更新；Homebrew 版改用 brew upgrade --cask claude-code）
claude doctor

# 3. 升级 Magpie 网关
magpie update

# 4. 按平台升级 OS 底座与 Oh My Zsh
# macOS: brew update && brew upgrade
# Ubuntu/Debian: sudo apt-get update && sudo apt-get upgrade -y
# Fedora: sudo dnf upgrade -y
omz update
```

更新后重跑第 10 节关键验收。需要锁定某个运行时或 CLI 版本时，直接把 `~/.config/mise/config.toml` 里的 `"latest"` 改为明确版本号再执行 `mise install`。

撤销某个 Agent 的 Magpie 接入：

```bash
magpie codex default
magpie claude default
```

确认 Agent 恢复正常后再决定是否 `magpie daemon stop`。从第 1.5 节备份恢复时只还原对应字段，不用旧备份整文件覆盖后来新增的配置，不删除 Docker volume、SSH 密钥或用户项目目录。

安装命令与配置清单于 2026-12-02 核对；在新设备执行时以各软件当前官方文档与实际帮助为准。
