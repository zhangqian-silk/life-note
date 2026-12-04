# 新机冷启动（人工直接复制执行）

> **适用对象**：刚拿到一台**全新 macOS 电脑或 Linux 服务器**的机主本人，或收到本仓库准备引导新机接入的 **Persona 助手**。
>
> **目标**：先 5 秒探测外网是否直连（能直连就完全跳过代理），再在 3 分钟内拉起引导 Agent（外网可达直接装官方正式渠道，后续无缝复用不重装；无代理则走 `npmmirror` 兜底），或接入已有 **Persona Hub** 由主对话远程操控完成后续持久化初始化。Windows 原生环境见 [Windows 专区](./windows/index.md)。

## 发给 Persona 助手时：总控接管协议

> **给 Persona 助手看**：当用户把本仓库（`zhangqian-silk/silk-hub`）发给你并说“帮我初始化一台新 Mac / 新服务器”时，请主动按下面 3 步主导整个流程，**不要让用户自己翻文档拼命令**：

1. **先帮用户明确三件事（开跑前对齐）**：
   - **装什么与选哪条路线**：确认新机系统（macOS 工作站 / Linux 服务器）、设备显示名，以及独立可选开关（Git/SSH、`gh` 登录与公钥上传、**Persona 角色 `[hub/node/manager/跳过]`**、**Google CLI `[gcloud/colab/gwscli/rclone/跳过]`**、Docker、Go、Magpie）。Persona 全平台（含 macOS）均**仅安装后台服务、通过 Web 访问，不安装桌面客户端应用**，详细分角色步骤见 [Persona 服务部署](./Persona.md)。默认直接走平台原生渠道（macOS 走 Homebrew + 官方安装器，默认含 **iTerm2**、**VS Code 设为默认文本编辑器**、**Git LFS**、**GitHub CLI `gh`**、**Xcodes** 与 **QQ / 微信 / Steam**；Linux 走系统源 + 官方安装器，默认含 **Git LFS** 与 **GitHub CLI `gh`**），仅在用户明确提出需要项目级多版本管理时才启用附录中的 `mise`。
   - **以后由谁更新**：遵循单来源原则（详见 [Environment.md 第 2 节](./Environment.md#_2-全平台工具清单与更新责任)），冷启动若装了官方原生版 `claude` / `codex` 则后续直接复用。
   - **哪些步骤需要本人操作**：提前告知 `sudo`、系统弹窗、浏览器登录、SSH 口令或凭据输入节点。
2. **直接给出当前 Hub 配对命令与极简引导步骤**：
   - **获取配对命令**（二选一）：
     - 若所在环境可直接操作当前主 Hub 且经用户确认，运行 `personad hub pair --machine <设备id> --add --name "<显示名>"` 生成配对链接并拼好安装命令；
     - 否则引导用户打开当前 Persona Web 端 **Machines › Add Computer** 复制配对命令（Linux 与 macOS 均直接走命令行 `install.sh --node --pair '<pairing link>'` 注册后台服务，不安装桌面客户端，统一通过 Web 访问），并在配对后点击 **This is my computer（这是我的电脑）**。
   - **同步给出最小引导 Agent 前置**（Persona 节点在远端通过拉起该机上的 Coding Agent 执行任务）：
     - 先让用户在新机执行下文「第 1 步」的 5 秒外网探测（测 GitHub / Google / OpenAI / Anthropic）：
       - **4/4 直连可用**：直接给官方原生安装（Claude Code `curl -fsSL https://claude.ai/install.sh | bash` 或 Codex `curl -fsSL https://chatgpt.com/codex/install.sh | sh` / macOS `brew install --cask codex`）+ API Key 或账号登录，**全程无需配代理**；
       - **直连不通**：给下文「第 1.2 节（已有代理）」或「第 2 步路径 2（无代理 `npmmirror` 兜底）」。
3. **新机上线后远程操控初始化**：
   - 用户确认配对完成后，调用 `machines_list` 验证新设备在线。
   - 若现有在线设备已有 `silk-hub` 仓库或非敏感配置模板（`launch/config/Brewfile`、`launch/config/iterm2-profile.json`、`launch/config/p10k.zsh.part-*`），优先用 `file_transfer` 同步到新机（SHA-256 校验，绝不传私钥/凭据）。
   - 调用 `task_plan(machine=<新设备>)` 派发初始化任务，严格按 [新设备持久化配置（三端统一操作手册）](./Environment.md) 运行 `envctl.py` 统一流程、在人工断点暂停提示，最后按四维验收标准输出脱敏交接报告。

---

## 冷启动全景：3 种入口怎么选？

|方式|适用场景|人工操作量|后续怎么推进|
|:---|:---|:---|:---|
|**方式 A：接入 Persona 远程接管**（已有 Persona 首选）|已在手机/现有机器使用 Persona，想直接让助手远程操控新机初始化|装好引导 Agent + 跑 1 行 Persona 配对命令|回到手机 Persona 主对话，由助手传模板并远程推进与验收|
|**方式 B：本机直装 Claude Code**（无代理单机推荐）|独立新机，无代理但手头有 DeepSeek 等国内 Anthropic 兼容 Key（或直连官方 Key）|复制 2–3 段命令，约 3 分钟|在终端把交接指令发给 `claude`|
|**方式 C：本机直装 Codex CLI**|外网直连 / 有代理 + OpenAI API Key / ChatGPT 账号，或有 Responses API 兼容网关|复制 2–3 段命令，约 3 分钟|在终端把交接指令发给 `codex`|

> 极简 Linux 容器若缺少 `curl` 或 `tar`，先补装：Ubuntu / Debian 执行 `sudo apt-get update && sudo apt-get install -y curl ca-certificates tar`，Fedora 执行 `sudo dnf install -y curl ca-certificates tar`。macOS 原生自带 `curl` 与 `tar`。
>
> 本文所有命令均兼容 macOS 默认 `zsh` 与 Linux 默认 `bash`。

---

## 第 1 步：5 秒检测外网直连状态（仅检验网络可达）

先测试当前网络能否直接访问 **GitHub、Google、OpenAI、Anthropic**（API 端点返回非 `000` 状态码表示网络层可达；注意这**不代表**模型授权或真实请求成功）：

```bash
(
  ok=0
  for item in \
    "GitHub|https://github.com" \
    "Google|https://www.gstatic.com/generate_204" \
    "OpenAI|https://api.openai.com/v1/models" \
    "Anthropic|https://api.anthropic.com"
  do
    name="${item%%|*}"
    url="${item#*|}"
    code="$(curl -sS -o /dev/null -w '%{http_code}' --connect-timeout 5 --max-time 8 "$url" 2>/dev/null || printf '000')"
    if [ "$code" != "000" ]; then
      printf '[OK]   %-10s (HTTP %s)\n' "$name" "$code"
      ok=$((ok + 1))
    else
      printf '[FAIL] %-10s (unreachable)\n' "$name"
    fi
  done
  printf '可达数: %d/4\n' "$ok"
)
```

按探测结果分流：

- **结果 `4/4` 全部 `[OK]`**：当前网络已可直连外网，**无需配置任何代理**，跳过 1.2 节直接进入**第 2 步路径 1**。
- **有 `[FAIL]` 且手头已有可用代理**（局域网网关 / SSH 转发 / 本机 Clash 端口）：执行下方 1.2 节导出代理环境变量，复测通过后进入**第 2 步路径 1**。
- **有 `[FAIL]` 且当前没有任何代理**：跳过 1.2 节直接进入**第 2 步路径 2（无代理镜像兜底）**。

### 1.2 （仅直连不通且已有代理时）配置终端代理环境变量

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

# 复测连通性
curl -fsSLI --max-time 8 https://github.com | head -n 1
```

临时关闭当前终端代理（切回直连）：

```bash
unset SETUP_PROXY_URL HTTP_PROXY HTTPS_PROXY http_proxy https_proxy ALL_PROXY all_proxy
```

> 以上变量仅对当前终端生效；如后续确实需要长期代理，将在 [代理软件与订阅配置](./Proxy.md) 中持久化到 Zsh 与后台服务。

---

## 第 2 步：安装引导 Agent（按探测结果二选一）

### 路径 1：外网直连可用或已配置代理（官方正式渠道，后续直接复用）

直接安装官方原生单二进制，**无需先装 Node.js**，且后续进入 [Environment.md](./Environment.md) 时可直接复用、不必重装（单机对同一工具只保留一个来源）：

```bash
# 选项 A：安装 Claude Code 官方原生版（入口 ~/.local/bin/claude，支持后台自动更新；严禁加 sudo）
curl -fsSL https://claude.ai/install.sh | bash
export PATH="$HOME/.local/bin:$PATH"
claude --version

# 选项 B：安装 Codex CLI 官方独立版（入口 ~/.local/bin/codex，Linux 与 macOS 通用）
# curl -fsSL https://chatgpt.com/codex/install.sh | sh
# export PATH="$HOME/.local/bin:$PATH"
# codex --version
```

> 若 macOS 已预先装好 Homebrew，且打算按默认路线让 Homebrew 管 Codex（或 Claude Code），也可直接执行 `brew install --cask codex`（或 `brew install --cask claude-code`），不要同时混装 Homebrew 版与独立脚本版。

### 路径 2：无代理 / 国内纯净新机（免代理镜像兜底）

无代理时 `claude.ai`、`chatgpt.com` 与 GitHub Releases 通常不可直连，而 `npmmirror` 可国内直连。下面下载当前平台的 Node 24 LTS 到临时目录 `~/.local/bootstrap-node`（无需 `sudo`、Homebrew 或 GitHub）：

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

接着在 **Claude Code** 与 **Codex CLI** 中二选一安装（无代理冷启动优先推荐 **Claude Code**）：

```bash
NPM_BOOTSTRAP_REGISTRY="${NPM_BOOTSTRAP_REGISTRY:-https://registry.npmmirror.com}"

# 选项 A：安装 Claude Code（无代理场景推荐，可直连国内 Anthropic 兼容接口）
npm install -g --registry="$NPM_BOOTSTRAP_REGISTRY" @anthropic-ai/claude-code@latest
claude --version

# 选项 B：安装 Codex CLI（有 Responses API 兼容网关时可选）
npm install -g --registry="$NPM_BOOTSTRAP_REGISTRY" @openai/codex@latest
codex --version
```

> `~/.local/bootstrap-node` 仅作冷启动兜底；后续在 [AI-CLI.md 第 2.3 节](./AI-CLI.md#_2-3-确认单来源并清理-local-bootstrap-node) 切换为正式渠道后会被清理，避免 PATH 中出现多份冲突副本。

---

## 第 3 步：通过 API Key 接入模型

为避免明文密钥进入 Shell 历史，以下模板全部采用无回显交互输入；后续若接入 Magpie 网关会统一清理这些临时直连变量。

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

### 方式 A2：Claude Code 官方 Anthropic API Key（直连可用或已配代理）

```bash
printf '请输入 Anthropic API Key（输入时不回显）: '
stty -echo; IFS= read -r ANTHROPIC_API_KEY; stty echo; printf '\n'
export ANTHROPIC_API_KEY

claude
```

### 方式 B1：Codex CLI 官方 OpenAI API Key（直连可用或已配代理）

```bash
printf '请输入 OpenAI API Key（输入时不回显）: '
stty -echo; IFS= read -r OPENAI_API_KEY; stty echo; printf '\n'
printf '%s' "$OPENAI_API_KEY" | codex login --with-api-key
unset OPENAI_API_KEY

codex
```

### 方式 B2：Codex CLI 无代理接入自定义兼容接口（需支持 OpenAI Responses API）

Codex CLI 默认走 OpenAI Responses 协议（`wire_api = "responses"`）。如有国内可直连且支持 Responses API 的网关，写入临时 provider 配置后启动（如仅有 Anthropic 兼容或纯 Chat Completions 接口，请改用方式 A1）：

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

## 第 4 步：交接给 Persona 或本机 Agent（二选一）

### 交接方式 1：接入 Persona Hub，由手机主对话远程操控（推荐）

把新电脑接入你现有的 **Persona Hub** 后，无需守在新机终端前，可直接由手机 Persona 主对话通过 `file_transfer` 传非敏感模板、`task_plan` 远程派单并全程督办四维验收。

1. **获取配对命令**：直接让当前 Persona 助手为你生成（或打开 Persona Web 端 **Machines › Add Computer** 选择系统复制配对命令；主 Hub 命令行方式为 `personad hub pair --machine <id> --add --name "<显示名>"`）。
2. **在新机安装并配对 Persona 后台服务**（全平台不装桌面客户端应用，统一通过 Web 端访问；若本机要装为 `hub` 或 `manager`，见 [Persona 服务部署](./Persona.md)）：

```bash
# Linux 与 macOS 通用（Active 模式，主动连 Hub，穿透 NAT，无需公网 IP 或 SSH）
# Linux 注册 systemd --user 服务，macOS 直接注册 launchd 服务，无需安装菜单栏 App
curl -fsSL https://github.com/nwverse/persona/releases/latest/download/install.sh | sh -s -- --node --pair '<pairing link>'

# 如该机器拥有稳定地址、希望由 Hub 主动连入，可改用 Passive 模式：
# curl -fsSL https://github.com/nwverse/persona/releases/latest/download/install.sh | sh -s -- --node --listen :18663
```

Windows 仅支持作为 Node 后台计划任务接入，按 [Persona 服务部署第 3.3 节](./Persona.md#_3-3-windows-powershell-纯后台计划任务-仅支持-node) 的 PowerShell 脚本安装校验即可。

3. **确认设备**：在手机或网页端点击 **This is my computer（这是我的电脑）**，确认新设备在线。
4. **回到手机 Persona 主对话发一句话接管**：

```text
新设备 <新机器名> 已连上 Persona。请按 zhangqian-silk/silk-hub 的 launch/Environment.md
远程操控这台设备完成持久化初始化：
- 设备定位：[macOS 长期工作站 / Linux 长期开发服务器]
- Git 身份：[姓名] <[邮箱]>（如不配 Git/SSH 请写「跳过」）
- 可选组件：gh登录=[需要/跳过]，Persona=[已接入node/需加装hub或manager/跳过]，Google CLI=[需要/跳过]，Docker=[需要/跳过]，Go=[需要/跳过]，Magpie=[新建/恢复备份/复用远端/跳过]

默认走平台原生渠道（macOS Homebrew / Linux 官方源）；先只读盘点与外网 4 站点探测（4/4 可达则跳过代理），列出安装计划（含复用现有与人工介入点）后再推进；
最后按「命令来源与版本 / Shell 与服务持久化 / 账号授权 / 真实请求」四维输出脱敏交接报告。
```

### 交接方式 2：在本机终端直接交给刚启动的 Agent

不经过 Persona 时，直接把下面这段指令发给刚刚打开的 `claude` 或 `codex`：

```text
请作为新设备初始化 Agent，完整阅读以下文档并按 launch/Environment.md 完成本机持久化环境配置：
- 主手册：https://zhangqian-silk.github.io/silk-hub/launch/Environment.html
  （配套分册：launch/Persona.md、launch/AI-CLI.md、launch/Skills.md、launch/Zsh.md、launch/Proxy.md、launch/config/tools.json；若本机已 clone silk-hub 仓库则直接读本地文件并优先使用 launch/tools/envctl.py）

我的本次配置参数：
- 设备定位：[macOS 长期工作站 / Linux 长期开发服务器]
- Git 身份：[姓名] <[邮箱]>（如不配 Git/SSH 请写「跳过」）
- 可选组件：gh登录=[需要/跳过]，Persona=[hub/node/manager/跳过（仅装后台服务，Web访问，不装客户端App）]，Google CLI=[需要/跳过]，Docker=[需要/跳过]，Go=[需要/跳过]，Magpie=[新建本机/恢复备份/复用远端/跳过]

执行要求：
1. 默认走平台原生安装渠道（仅当我明确需要多版本切换时再按附录 A 启用 mise）；先做只读盘点（含外网 4 站点探测与已有工具冲突检查）、给出安装计划与仓库外备份，再分阶段推进。
2. 已有可用且满足基线的安装优先复用；每台机器对每个工具只保留单一来源。
3. 遇到 sudo、系统弹窗、浏览器登录、SSH 口令或 API Key/订阅输入时暂停并明确提示我操作，完成后从该步续跑。
4. 最后按「命令来源与版本 / Shell 与服务持久化 / 账号授权 / 真实请求」四维逐项标注通过/按选项跳过/待人工操作/失败，输出脱敏交接报告。
```

---

冷启动完成后，全平台工具清单、`envctl.py` 统一安装流与四维验收见下一页：[新设备持久化配置（三端统一操作手册）](./Environment.md)。
