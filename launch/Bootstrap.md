# 新机冷启动（人工直接复制执行）

> **适用对象**：刚拿到一台**全新 macOS 电脑或 Linux 服务器**的机主本人。
>
> **目标**：3 分钟内在纯净系统上拉起第一个引导 Agent（支持**无代理国内直连**或**已有代理**），然后直接交由本机 Agent 或你的 **Persona 主对话**接管后续全部持久化配置。Windows 原生环境见 [Windows 专区](./windows/index.md)。

## 冷启动全景：3 种入口怎么选？

|方式|适用场景|人工操作量|后续怎么推进|
|---|---|---|---|
|**方式 A：本机直装 Claude Code**（无代理推荐）|全新电脑，暂时没有代理，手头有 DeepSeek 等国内 Anthropic 兼容 API Key（或官方 Key）|复制 3 段命令，约 3 分钟|直接在终端把交接指令发给 `claude`|
|**方式 B：本机直装 Codex CLI**|已有代理 + OpenAI API Key，或有支持 OpenAI Responses API 的直连网关|复制 3 段命令，约 3 分钟|直接在终端把交接指令发给 `codex`|
|**方式 C：接入 Persona 远程接管**|你已在手机/现有机器上使用 Persona，希望由主对话远程传配置并全程督办初始化|完成引导 Agent 后，再跑 1 行 Persona 配对命令|合上新机终端，在手机 Persona 主对话发一句话接管|

> 极简 Linux 容器如果连 `curl` 或 `tar` 都没有，先补装基础命令：Ubuntu / Debian 执行 `sudo apt-get update && sudo apt-get install -y curl ca-certificates tar`，Fedora 执行 `sudo dnf install -y curl ca-certificates tar`。macOS 原生自带 `curl` 与 `tar`。
>
> 本文所有命令同时兼容 macOS 默认 `zsh` 与 Linux 默认 `bash`，可直接复制执行。

---

## 第 1 步（可选）：已有代理时配置终端代理环境变量

如果你手头已经有可用代理（局域网代理网关、SSH 转发端口、或本机已开的 Clash 端口），先在当前终端导出代理变量；**当前没有代理请直接跳过本步，进入第 2 步的路径 2**。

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

需要临时关闭当前终端代理（切回直连）时执行：

```bash
unset SETUP_PROXY_URL HTTP_PROXY HTTPS_PROXY http_proxy https_proxy ALL_PROXY all_proxy
```

> 这些变量仅对当前终端生效；后续 Agent 会在 [代理软件与订阅配置](./Proxy.md) 中把代理持久化到 Zsh 与后台服务。

---

## 第 2 步：安装引导 Agent（按网络条件二选一）

### 路径 1：已有代理或海外直连（最省事，原生二进制，无需 Node）

直接安装官方原生版 Claude Code（独立单二进制，不依赖 Node.js，支持后台自动更新）：

```bash
curl -fsSL https://claude.ai/install.sh | bash
export PATH="$HOME/.local/bin:$PATH"
claude --version
```

> 在 macOS 上如果已有 Homebrew 且更偏好 Codex，也可直接执行 `brew install --cask codex` 或 `brew install --cask claude-code`。

### 路径 2：无代理 / 国内纯净新机（免代理镜像兜底）

无代理时 `claude.ai` 与 GitHub Releases 通常不可直连，而 `npmmirror` 可国内高速直连。下面直接下载当前平台的 Node 24 LTS 到临时目录 `~/.local/bootstrap-node`（无需 `sudo`、无需 Homebrew、无需 GitHub）：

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

接着在 **Claude Code** 和 **Codex CLI** 中二选一安装（无代理冷启动优先推荐 **Claude Code**）：

```bash
NPM_BOOTSTRAP_REGISTRY="${NPM_BOOTSTRAP_REGISTRY:-https://registry.npmmirror.com}"

# 选项 A：安装 Claude Code（无代理场景推荐，可直连国内 Anthropic 兼容接口）
npm install -g --registry="$NPM_BOOTSTRAP_REGISTRY" @anthropic-ai/claude-code@latest
claude --version

# 选项 B：安装 Codex CLI（有 Responses API 兼容网关时可选）
npm install -g --registry="$NPM_BOOTSTRAP_REGISTRY" @openai/codex@latest
codex --version
```

> `~/.local/bootstrap-node` 仅作冷启动兜底；后续 Agent 打通代理并装好正式原生版与 `mise` 后，会自动清理这个临时目录，不留冗余副本。

---

## 第 3 步：通过 API Key 接入模型

为避免明文密钥进入 Shell 历史，以下模板全部采用无回显交互输入；后续接入 Magpie 后会统一清理这些临时直连变量。

### 方式 A1：Claude Code 无代理直连（DeepSeek 等国内 Anthropic 兼容接口）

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

### 方式 A2：Claude Code 官方 Anthropic API Key（需代理或海外直连）

```bash
printf '请输入 Anthropic API Key（输入时不回显）: '
stty -echo; IFS= read -r ANTHROPIC_API_KEY; stty echo; printf '\n'
export ANTHROPIC_API_KEY

claude
```

### 方式 B1：Codex CLI 官方 OpenAI API Key（需代理或海外直连）

```bash
printf '请输入 OpenAI API Key（输入时不回显）: '
stty -echo; IFS= read -r OPENAI_API_KEY; stty echo; printf '\n'
printf '%s' "$OPENAI_API_KEY" | codex login --with-api-key
unset OPENAI_API_KEY

codex
```

### 方式 B2：Codex CLI 无代理接入自定义兼容接口（需支持 OpenAI Responses API）

Codex CLI 默认走 OpenAI Responses 协议（`wire_api = "responses"`）。如有国内可直连且支持 Responses API 的网关，写入临时 provider 配置后启动（如只有 Anthropic 兼容或纯 Chat Completions 接口，请改用方式 A1）：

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

---

## 第 4 步：交接给 Agent 执行完整初始化（二选一）

引导 Agent 就绪后，你可以选择**在本机终端直接交接**，或者**接入 Persona 由手机主对话远程接管**。

### 交接方式 1：在本机终端直接交给刚启动的 Agent

把下面这段指令直接复制发给刚刚打开的 `claude` 或 `codex`（按实际情况填好方括号里的选项）：

```text
请作为新设备初始化 Agent，完整阅读以下文档并严格按其中第 1–10 节完成本机持久化环境配置：
- 持久化配置手册：https://zhangqian-silk.github.io/life-note/launch/Environment.html
  （配套分册：launch/Proxy.md、launch/Zsh.md、launch/config/mise.toml；若本机已 clone life-note 仓库则直接读本地文件）

我的本次配置参数：
- 设备定位：[macOS 长期工作站 / Linux 长期开发服务器]
- 网络策略：[已有代理环境变量 / 需安装代理软件并导入订阅 / 暂不装代理，先走国内镜像]
- Git 身份：[姓名] <[邮箱]>
- 可选组件：Docker=[需要/暂不]，Go=[需要/暂不]，Magpie=[新建本机/恢复备份/复用远端/暂不]

执行要求：
1. 先做环境探测与仓库外配置备份，向我汇报本机现状和缺省参数确认表，再分阶段推进。
2. 遇到 sudo、密码、API Key、订阅链接、浏览器登录等人工交互项时停下来明确提示我操作。
3. 每阶段做实际命令验收，不跳过失败步骤；全部完成后输出脱敏交接报告。
```

### 交接方式 2：通过 Persona Link 接入主 Hub，由手机主对话远程接管

如果你已经有一套运行中的 **Persona Hub**，可以让现有 Persona 主对话跨设备远程操控新电脑完成初始化，好处是：

- **无需守在新机终端前**：派单、督办、验收和授权确认全部在手机 Persona App 里完成。
- **配置直接跨机同步**：主对话可通过 Persona 的 `file_transfer`（带 SHA-256 校验，自动拦截私钥/凭据）把现有开发机的 `mise.toml`、`.p10k.zsh` 等非敏感配置直接发到新电脑。
- **无需 SSH 或公网 IP**：通过 `persona-link` 主动连接（Active 模式）穿透 NAT，安全边界清晰。

> 前置条件：Persona 节点通过拉起目标机上的 Coding Agent 执行任务，因此新机仍需先完成上面的第 2–3 步（确保本机至少有一个可用的 `claude` 或 `codex`，且能在当前终端正常对话）。

1. **在已有 Persona Web 端生成配对命令**：打开 **Machines › Add Computer**，选择目标系统，复制生成的配对链接与安装命令（或在主 Hub 终端执行 `personad hub pair --machine <新机器名> --add`）。
2. **在新机安装并配对 Persona Link + Node**：

```bash
# Linux 服务器（Active 模式，主动连 Hub，穿透 NAT）
curl -fsSL "https://<你的 Persona 站点>/install.sh" | sh -s -- --node --pair '<pairing link>'

# 如该服务器拥有稳定内网/公网地址、希望由 Hub 主动连入，可改用 Passive 模式：
# curl -fsSL "https://<你的 Persona 站点>/install.sh" | sh -s -- --node --listen :18663
```

macOS 可直接安装 **Persona Link** 菜单栏 App，在配对窗口粘贴 `<pairing link>` 完成接入（或同样通过 `--node --pair` 安装 launchd 服务）。

3. **在手机 / 网页端确认设备**：点击 **This is my computer（这是我的电脑）**，确认新设备出现在 Persona 在线电脑列表。
4. **回到手机 Persona 主对话发送远程接管指令**：

```text
新设备 <新机器名> 已经连上 Persona。请按 zhangqian-silk/life-note 的 launch/Environment.md
帮我远程完成这台设备的持久化初始化：
- 设备定位：[macOS 长期工作站 / Linux 长期开发服务器]
- 网络策略：[已有代理 / 装订阅客户端 / 暂不装代理走国内镜像]
- Git 身份：[姓名] <[邮箱]>
- 可选组件：Docker=[需要/暂不]，Go=[需要/暂不]，Magpie=[新建/恢复备份/复用远端/暂不]

如现有开发机已有 life-note 仓库或非敏感配置模板（mise.toml、p10k 配置等），
可直接用 file_transfer 同步过去，再用 task_plan 在 <新机器名> 上派单推进与验收。
```

---

冷启动完成后，完整安装与验收细节见下一页：[新设备持久化配置（Agent 执行手册）](./Environment.md)。
