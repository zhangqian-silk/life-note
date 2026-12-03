# 新设备持久化配置（Agent 执行手册）

> **还没把新机连上 Persona 或还没跑起引导 Agent？** 请先看上一页 [新机冷启动（人工直接复制执行）](./Bootstrap.md)——里面包含给 Persona 助手的总控接入指引，以及纯净系统 3 分钟冷启动命令。Windows 原生环境见 [Windows 专区](./windows/index.md)。

本手册同时面向**执行任务的 Agent** 和**审阅/排查的机主本人**：

- **给人看**：每节开头用一句话说明“为什么做、装什么、要不要人工配合”，方便你随时掌控进度和理解整台机器的结构。
- **给 Agent 看**：所有步骤按依赖编号、幂等合并、不破坏已有配置，且配有明确的验收命令与红线约束。

---

## 全景速览：这台机器将如何组织与维护？

长期用一台 Mac 或 Linux 服务器，最容易踩的坑是工具来源五花八门（apt、brew、git clone、curl 脚本、npm 全局包混装），半年后升级必冲突、换机必漏配。本方案采用**「4 层职责分工」**收口，跨 macOS 与 Linux 统一管理：

|维护层|管什么|统一工具|日常升级|
|---|---|---|---|
|**第 1 层：OS 底座与 GUI**|系统基础包、编译链、`zsh`、`git`、`tmux`、Docker、字体、桌面代理|Linux 用 `apt`/`dnf`；macOS 用 Homebrew|系统更新 / `brew upgrade`|
|**第 2 层：运行时与跨平台 CLI**|`node`、`pnpm`、`python`、`uv`、`fzf`、`zoxide`、`ripgrep`、`jq`、`gh`、**原生 `codex`**、按需 `go`|**`mise`**（单一清单 `launch/config/mise.toml`）|**`mise up`** 一条命令升级|
|**第 3 层：热更新与守护组件**|**原生 Claude Code**、**Magpie 网关**、Mihomo / Clash Verge Rev、Oh My Zsh / P10k|保留各自官方安装器与守护服务|Claude 自动更新、`magpie update`、`omz update`|
|**第 4 层：配置与持久化底座**|`.zshrc`、`.zshenv`、`.p10k.zsh`、`.gitconfig`、`.tmux.conf`；Linux `linger`/`environment.d`；macOS `launchd`/Keychain|仓库 `launch/config/`（多机进阶可选 `chezmoi`）|拉取仓库合并或 `chezmoi update`|

### 执行路线图与人机分工

|阶段|主要动作|需要人工配合吗？|
|---|---|---|
|**1. 探测与备份**|识别系统/架构/网络现状，将旧配置备份到仓库外|仅确认缺省参数（Git 身份、网络模式等）|
|**2. OS 底座工具**|安装 `zsh`、`git`、`tmux`、编译链、Homebrew（Mac）|可能需要输入 `sudo` 密码 / 点选 Xcode 弹窗|
|**3. 网络探测与按需代理**|先实测 GitHub / Google / OpenAI / Anthropic 连通性；**直连全通则直接跳过代理配置**|仅在直连不通且需装代理时提供订阅或代理地址|
|**4. Git 与 SSH**|设置提交身份、全局忽略、`ed25519` 密钥与保活|需要设置密钥口令并登记公钥到 Git 服务|
|**5. `mise` 与 Zsh**|一条 `mise install` 拉齐运行时与 CLI，配好 Zsh 生态|全自动（字体在显示终端的电脑设置）|
|**6. 原生 Claude 与收口**|安装原生版 Claude Code，清理冷启动临时 Node，`gh` 登录|`gh auth login` 需浏览器确认|
|**7. Docker 与可选 Go**|按需安装 Docker Engine / Desktop 与 Go|可能需要 `sudo` 或确认 Docker Desktop 弹窗|
|**8. 持久化底座**|Linux `linger` + `environment.d` + `tmux`；Mac Keychain + `launchd`|Linux `enable-linger` 需 `sudo`|
|**9. Magpie 网关**|安装 daemon，接入 provider/备份，绑定模型并清理临时变量|需输入 API Key / 订阅登录 / 备份口令|
|**10. 验收与交接**|核对版本、路径唯一性、持久化与双 CLI 真实对话冒烟|查阅最终脱敏交接报告，处理待办项|

---

## 1. 环境探测、参数确认与配置备份

> **本节目标**：动手前摸清机器现状并做安全备份，避免误覆盖已有配置。 ｜ **人工配合**：确认缺失参数（姓名/邮箱、网络模式、可选组件）。

### 给 Agent 的红线约束

- **逐节执行并验证**：任何步骤失败先排查原因，不要把多节拼成一个脚本盲跑。
- **单一安装来源**：特别是 `claude` 和 `codex`，切换为原生二进制后必须清理冷启动阶段的 `~/.local/bootstrap-node`，杜绝 `PATH` 冲突。
- **幂等合并**：保留已有代理、PATH、Git 身份、SSH 密钥、MCP、skills 与其他 provider，不整文件覆盖。
- **凭据零泄露**：API Key、Token、订阅链接、备份口令与带 key 的 Web URL 严禁写入仓库、日志、历史记录或最终报告。
- **以真实对话为准**：不要把 `--version` 通过或 `/v1/models` 返回当成“模型可用”；遇 `sudo` 或交互登录及时提示用户，并继续完成其余独立步骤。

### 待确认参数表

|参数|用途|默认策略|
|---|---|---|
|系统、架构、普通用户名、`sudo` 可用性|自动匹配命令分支|本机检测|
|`DEVICE_ROLE`（macOS 工作站 / Linux 服务器）|决定桌面工具 vs 服务端持久化项|用户指定或按系统判断|
|`NETWORK_MODE`（`direct` 直连 / `existing_proxy` 已有代理 / `subscription` 订阅客户端 / `mirror` 无代理镜像）|决定第 3 节是否跳过代理以及后续镜像变量|由第 1 节探针自动判定，直连全通默认 `direct`|
|`GIT_USER_NAME`、`GIT_USER_EMAIL`|Git 提交身份|优先保留已有值，缺失问用户|
|`PROXY_SUBSCRIPTION_URL`、内部直连域名、内部 CA（如需）|配置代理客户端与 `NO_PROXY`|用户通过安全渠道提供|
|可选组件（Docker / Go / Magpie 模式）|避免轻量设备装冗余软件|默认 Docker=是、Go=按需、Magpie=本机新建|
|Provider 来源与双 CLI 默认模型 ID|第 9 节接入与绑定|从 `magpie models` 实际列表选取|

### 只读探测与外网连通性检查

先检查系统、已有工具、冷启动状态，并**实测 GitHub / Google / OpenAI / Anthropic 连通性**（API 端点返回非 `000` 状态码即视为网络可达）：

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
    printf '[NET OK]   %-10s (HTTP %s)\n' "$name" "$code"
    ok=$((ok + 1))
  else
    printf '[NET FAIL] %-10s (unreachable)\n' "$name"
  fi
done
printf 'NET_REACHABLE=%d/4\n' "$ok"
```

### 仓库外配置备份

修改任何配置前，将已存在的文件备份到仓库之外（目录 `700`、敏感文件 `600`），记录备份路径以便随时回退：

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

---

## 2. 安装 OS 底座工具（第 1 层）

> **本节目标**：用系统包管理器装齐底座工具、编译链与基础运维命令；跨平台开发 CLI（`fzf`、`zoxide`、`rg`、`jq`、`gh`、`uv`、`codex`）留给第 5 节的 `mise` 统一管，避免重复安装。 ｜ **人工配合**：可能需要 `sudo` 密码或确认 macOS Xcode 弹窗。

仅执行与当前系统匹配的分支。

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

先确认 Xcode Command Line Tools 已安装（未安装时运行 `xcode-select --install` 并等待系统弹窗完成）：

```bash
xcode-select -p
```

再检查并安装 [Homebrew](https://brew.sh/)（无代理且直连 GitHub 不通时，先完成第 3 节代理配置再装，或改用国内镜像源）：

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

按实际安装路径加载 Homebrew（Apple Silicon 通常为 `/opt/homebrew`，Intel 为 `/usr/local`），安装基础工具：

```bash
if [ -x /opt/homebrew/bin/brew ]; then
  eval "$(/opt/homebrew/bin/brew shellenv)"
elif [ -x /usr/local/bin/brew ]; then
  eval "$(/usr/local/bin/brew shellenv)"
fi
brew install git git-lfs wget tmux tree htop rsync pkgconf
```

将 `brew shellenv` 幂等合并到 `~/.zprofile`（避免重复追加）；严禁使用 `sudo brew install`。

---

## 3. 网络探测与按需代理配置

> **本节目标**：先看第 1 节的外网实测结果——**如果 GitHub、Google、OpenAI、Anthropic 已经全部直连可达，直接跳过代理配置**；只有确实访问受限时，才按需配置代理或国内镜像。 ｜ **人工配合**：直连可达时**无需任何操作**；仅在需要装订阅代理时提供订阅链接。

按第 1 节 `NET_REACHABLE` 探测结果自动分流：

- **模式 A（`direct`，`4/4` 全部可达且无额外代理需求）**：**直接跳过 [Proxy.md](./Proxy.md)**——不安装 Clash Verge Rev / Mihomo，不写 `~/.config/life-note/proxy.env`、`environment.d`、Docker 代理和 Magpie 代理，直接进入本文第 4 节。（若本机是通过已有系统代理才达到 `4/4`，按原样保留已有配置即可。）
- **模式 B（存在不可达项，但用户有现成代理地址）**：按 [Proxy.md 第 3 节](./Proxy.md#_3-连接终端、后台服务、magpie-与-docker) 将已有代理地址持久化到 `~/.config/life-note/proxy.env`（及 Linux 的 `~/.config/environment.d/`），然后重跑外网探测确认 `4/4`。
- **模式 C（存在不可达项，需要安装订阅代理）**：按 [代理软件与订阅配置](./Proxy.md) 部署桌面 Clash Verge Rev 或 Linux 服务器 Mihomo + `systemd --user`，导入订阅并验收节点。
- **模式 D（暂时无代理）**：跳过代理客户端，后续在 `mise`、Node、`uv` 步骤显式开启国内镜像，将强依赖外网的工具记录在待办中。

完成后继续本文第 4 节。

---

## 4. Git、SSH 与全局忽略

> **本节目标**：配好提交身份、防止 Agent 本地私有文件误提交进仓库，并配好 SSH 密钥与断线保活。 ｜ **人工配合**：提供 Git 姓名/邮箱（若缺失）、输入密钥口令并登记公钥。

### 4.1 Git 提交身份与全局忽略

先检查已有值，不从系统登录名猜测姓名和邮箱：

```bash
git config --global --get user.name || true
git config --global --get user.email || true
```

缺失时再写入，并初始化 `git-lfs`：

```bash
: "${GIT_USER_NAME:?先设置用户提供的 Git 姓名}"
: "${GIT_USER_EMAIL:?先设置用户提供的 Git 邮箱}"
git config --global user.name "$GIT_USER_NAME"
git config --global user.email "$GIT_USER_EMAIL"
git config --global init.defaultBranch main
git lfs install
```

写入全局忽略文件 `~/.gitignore_global`，自动排除本地 Agent 私有配置和系统临时文件：

```bash
touch "$HOME/.gitignore_global"
for pattern in '**/.claude/settings.local.json' '.DS_Store' '*.swp'; do
  grep -qxF "$pattern" "$HOME/.gitignore_global" || printf '%s\n' "$pattern" >> "$HOME/.gitignore_global"
done
git config --global core.excludesfile "$HOME/.gitignore_global"
```

### 4.2 SSH 密钥与连接保活

没有 `ed25519` 密钥时交互生成（绝不覆盖已有私钥）：

```bash
if [ ! -e "$HOME/.ssh/id_ed25519" ]; then
  ssh-keygen -t ed25519 -C "$GIT_USER_EMAIL"
fi
```

幂等追加 SSH 连接保活与身份隔离配置（macOS 自动启用钥匙串托管，不覆盖已有 Host 块）：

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

将 `.pub` 公钥登记到 GitHub / 公司 Git 平台后，用 `git ls-remote <仓库地址>` 验证连通性。不要把私钥复制进仓库，也不要关闭主机密钥校验。

---

## 5. 安装 `mise` 统一工具链与 Zsh 环境（第 2 层）

> **本节目标**：用一份声明式清单 `mise.toml` 一次性拉齐 Node、Python、`uv`、`fzf`、`zoxide`、`ripgrep`、`jq`、`gh` 与原生版 `codex`，再配好 Zsh 主题与插件，彻底告别零散脚本。 ｜ **人工配合**：无（若需本机终端显示图标，最后在终端设置字体即可）。

### 5.1 安装 `mise` 并应用统一清单

按 [mise 官方文档](https://mise.jdx.dev/getting-started.html) 安装用户级单二进制（无需 `sudo`；macOS 也可用 `brew install mise`，二选一不重复装）：

```bash
if ! command -v mise >/dev/null 2>&1 && [ ! -x "$HOME/.local/bin/mise" ]; then
  curl -fsSL https://mise.run | sh
fi
export PATH="$HOME/.local/bin:$HOME/.local/share/mise/shims:$PATH"
mise --version
```

将仓库里的 `launch/config/mise.toml` 放到 `~/.config/mise/config.toml`（已有配置时只合并缺失工具，不覆盖用户自定义版本）：

```bash
mkdir -p "$HOME/.config/mise"
if [ ! -e "$HOME/.config/mise/config.toml" ]; then
  cp launch/config/mise.toml "$HOME/.config/mise/config.toml"
fi
```

> 无代理模式下可先导出 `export MISE_NODE_MIRROR_URL="https://npmmirror.com/mirrors/node/"`、`export npm_config_registry="https://registry.npmmirror.com"` 和 `export UV_DEFAULT_INDEX="https://pypi.tuna.tsinghua.edu.cn/simple"`。

一键安装并核验清单中的所有工具：

```bash
mise install
mise ls
node -v && pnpm -v && python3 --version && uv --version
fzf --version && zoxide --version && rg --version | head -n 1 && jq --version && gh --version | head -n 1
codex --version
```

### 5.2 配置 Zsh 配套环境

执行 [Zsh 环境配置](./Zsh.md) 的第 1–11 节，完成 Zsh、Oh My Zsh、Powerlevel10k（仓库配套「海上生明月」`.p10k.zsh`）、补全与高亮插件、`mise activate zsh`、`fzf`/`zoxide` 集成、`~/.zshenv`（含 `mise/shims`）和 Nerd Font 配置。

验收通过后返回本文第 6 节。

---

## 6. 正式安装原生版 Claude Code、授权 `gh` 并清理冷启动残留

> **本节目标**：把 Claude Code 切换为官方原生二进制（不绑定 Node 版本、支持自动更新），确认 `claude` 与 `codex` 来源唯一后，清理冷启动阶段的临时目录。 ｜ **人工配合**：如需使用 `gh`，配合完成浏览器授权。

### 6.1 安装官方原生版 Claude Code

按 [Claude Code 官方安装说明](https://code.claude.com/docs/en/setup) 安装原生二进制到 `~/.local/bin/claude`（macOS 也可用 `brew install --cask claude-code`，二选一不混装）：

```bash
curl -fsSL https://claude.ai/install.sh | bash
export PATH="$HOME/.local/bin:$PATH"
claude --version
claude doctor
```

> 如果设备仍处于纯无代理网络、暂时连不上 `claude.ai`，可先执行 `mise use -g "npm:@anthropic-ai/claude-code@latest"`（配合 `npm_config_registry=https://registry.npmmirror.com`）过渡；代理打通后再切换回原生安装器并执行 `mise unuse -g "npm:@anthropic-ai/claude-code"`。

### 6.2 核验双 CLI 来源唯一并清理临时 Node

确认 `codex` 与 `claude` 均不再指向 `~/.local/bootstrap-node` 或冗余旧副本：

```bash
which -a codex || true
which -a claude || true
```

验证通过后移除冷启动临时目录：

```bash
if [ -d "$HOME/.local/bootstrap-node" ]; then
  rm -rf "$HOME/.local/bootstrap-node"
fi
```

> 正在运行冷启动引导 Agent 时删除该目录不会中断当前会话；重开终端后会直接启用正式原生版。

### 6.3 GitHub CLI 授权（按需）

`gh` 已由第 5 节的 `mise` 装好。如需提 Issue / PR 或托管 HTTPS Git 凭据，交互完成登录：

```bash
gh auth status || gh auth login
gh auth setup-git
```

---

## 7. Docker 与可选语言运行时

> **本节目标**：按需安装容器环境与 Go 工具链；Python 3 与 `uv` 已在第 5 节装齐（项目内用 `uv venv` 或 `python3 -m venv .venv`，把 `.venv/` 写进 `.gitignore`，不执行 `sudo pip`）。 ｜ **人工配合**：Linux 安装 Docker 需 `sudo`，macOS 首次打开 Docker Desktop 需点选确认。

### 7.1 Docker 与 Compose（按需）

已有 Docker、Podman 或 containerd 时先确认用途，不自动卸载。

#### Ubuntu / Debian：Docker Engine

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

Linux 安装后：如第 3 节启用了代理，先按 [Proxy.md 的 Linux Docker 代理配置](./Proxy.md#linux-docker-engine) 设置服务代理（直连 `direct` 模式可跳过）；再执行 `sudo docker compose version` 与 `sudo docker run --rm hello-world`。默认通过 `sudo docker` 使用；若需免 sudo 按 [Linux post-install](https://docs.docker.com/engine/install/linux-postinstall/) 加入 `docker` 组，绝不放宽 socket 权限。

#### macOS：Docker Desktop

```bash
brew install --cask docker-desktop
open -a Docker
```

首次启动完成后，若第 3 节启用了代理再按 [macOS Docker Desktop 代理配置](./Proxy.md#macos-docker-desktop) 启用系统代理（直连模式跳过），然后验证：

```bash
docker version
docker compose version
docker run --rm hello-world
```

### 7.2 Go 工具链（可选，按需启用）

直接交给 `mise` 管理，不需要手工下载解压：

```bash
mise use -g go@latest
go version
```

国内/无代理开发 Go 项目时可补充 `go env -w GOPROXY=https://goproxy.cn,direct`。

---

## 8. 持久化运行配置（Linux 服务器 vs macOS）

> **本节目标**：让这台机器真正达到“长期在线、断网不丢任务、重启自动恢复”的标准。 ｜ **人工配合**：Linux 启用 `linger` 需 `sudo`；macOS 登记钥匙串可能需输入密钥口令。

### 8.1 Linux 持久服务器

1. **开启用户级 `linger`**（关键：否则退出 SSH 后，`systemd --user` 下的 Mihomo、Magpie 等服务会被自动终止）：

```bash
sudo loginctl enable-linger "$USER"
loginctl show-user "$USER" -p Linger
```

期望输出 `Linger=yes`。

2. **后台服务继承代理**：如启用了代理，确认已落盘 [Proxy.md 的 environment.d 配置](./Proxy.md#linux-systemd-用户服务环境变量) 并执行 `systemctl --user daemon-reload`。
3. **非交互命令 PATH 兜底**：确认 `~/.zshenv`（由 [Zsh.md](./Zsh.md) 维护）已加入 `$HOME/.local/bin` 与 `$HOME/.local/share/mise/shims`，保证 `ssh host 'command'` 与后台任务能找到所有工具。
4. **`tmux` 长会话持久化**：幂等写入轻量 `~/.tmux.conf`，日常远程开发和长任务统一放在 `tmux new -s work` 中，断线重连只需 `tmux attach`：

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
2. **SSH 密钥托管进 Keychain**（重启后无需反复输口令）：

```bash
[ -f "$HOME/.ssh/id_ed25519" ] && ssh-add --apple-use-keychain "$HOME/.ssh/id_ed25519"
```

3. **常驻服务与防休眠**：
   - Clash Verge Rev 开启「开机自启」与「系统代理」。
   - Magpie 通过第 9 节注册为 `launchd` 常驻服务。
   - 跑长任务或作为远程节点时，可用 `caffeinate -dimsu` 防止自动休眠。

### 8.3 多机配置同步建议（第 4 层）

- **轻量方案（默认）**：以本仓库 `launch/config/`（`mise.toml`、`p10k.zsh.part-*`）作为唯一基线，同步时拉取最新仓库由 Agent 幂等合并。
- **进阶方案**：拥有 3 台以上长期设备时，可执行 `mise use -g chezmoi`，用 `chezmoi` 模板化同步多机 dotfiles（天然区分 Mac/Linux 且隔离私钥）。

---

## 9. 安装并接入 Magpie 网关（第 3 层）

> **本节目标**：安装 [yetone/magpie](https://github.com/yetone/magpie) 作为本地统一模型网关，统一管理 API Key、Relay 与订阅，把 Codex 和 Claude Code 绑定到选定模型，并清理冷启动阶段的临时直连变量。 ｜ **人工配合**：输入 API Key / 备份口令或完成订阅登录。

### 9.1 安装与常驻守护

```bash
# 默认构建：macOS / Linux 桌面
curl -fsSL https://usemagpie.ai/install.sh | sh
```

无图形界面的 Linux 服务器使用终端构建**代替**上一条：

```bash
curl -fsSL https://usemagpie.ai/install.sh | sh -s -- --tui
```

注册并启动常驻服务：

```bash
magpie --version
magpie daemon install --web
magpie daemon start
magpie daemon status
curl --noproxy '*' -fsS http://127.0.0.1:3425/
```

安装后：如第 3 节启用了代理，先按 [Proxy.md 的 Magpie 后台服务配置](./Proxy.md#magpie-后台服务) 配置本机代理（直连 `direct` 模式跳过），再添加 provider。网关默认 `127.0.0.1:3425`，Web 默认 `3430`；使用 `magpie daemon status` 输出的实际登录链接，切勿将带 key 的 URL 写入仓库或报告。

### 9.2 接入 Provider（三选一）

- **路径 A：新建本机配置（默认）**。打开 Web 登录链接，在 Providers 页面添加 API Key、内部 Relay 或订阅。命令行无回显添加 DeepSeek preset 示例：

```bash
if [ -z "${DEEPSEEK_API_KEY:-}" ]; then
  printf 'DeepSeek API key: ' >&2
  stty -echo; IFS= read -r DEEPSEEK_API_KEY; stty echo; printf '\n' >&2
fi
: "${DEEPSEEK_API_KEY:?需要有效的 DeepSeek API key}"
magpie provider add deepseek "$DEEPSEEK_API_KEY"
unset DEEPSEEK_API_KEY
```

已确认协议为 OpenAI 兼容的 Relay 参考（其他协议优先在 Web 表单配置）：

```bash
: "${RELAY_BASE_URL:?提供包含实际 API 前缀的 Relay 地址}"
: "${RELAY_API_KEY:?提供 Relay API key}"
magpie provider add relay "url=$RELAY_BASE_URL" "key=$RELAY_API_KEY"
unset RELAY_API_KEY
```

共享设备优先在 Web 界面输入凭据；修改已有项用 `magpie provider set <现有id> ...`。如需 Factory 订阅：

```bash
magpie plugin add @magpie-community/opencode-factory-auth
magpie plugin login factory
```

ChatGPT / Claude 订阅可在 Magpie 中添加，或先完成官方登录后由 Magpie 自动发现。

- **路径 B：恢复旧设备的 Magpie 加密备份**（不覆盖本机 `.codex` / `.claude` 目录）：

```bash
: "${MAGPIE_BACKUP:?提供本机已安全接收的 Magpie 备份路径}"
magpie restore --no-agents --no-library "$MAGPIE_BACKUP"
magpie daemon restart
```

- **路径 C：复用远端 Magpie 网关**（通过 SSH 端口转发，无需复制远端订阅凭据）：

```bash
: "${MAGPIE_SSH_TARGET:?提供 user@host}"
ssh -N -o ExitOnForwardFailure=yes \
  -L 127.0.0.1:13425:127.0.0.1:3425 "$MAGPIE_SSH_TARGET"
```

在另一终端用远端网关调用凭据接入：

```bash
: "${MAGPIE_GATEWAY_KEY:?通过安全渠道提供远端网关调用凭据}"
magpie provider add remote-magpie \
  url=http://127.0.0.1:13425/v1 "key=$MAGPIE_GATEWAY_KEY"
unset MAGPIE_GATEWAY_KEY
```

### 9.3 绑定双 CLI 默认模型并清理冷启动临时变量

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

**清理冷启动直连残留（关键）**：

- 从当前终端与 Shell 配置中移除 [Bootstrap.md](./Bootstrap.md) 阶段临时导出的 `ANTHROPIC_BASE_URL`、`ANTHROPIC_AUTH_TOKEN`、`ANTHROPIC_API_KEY`、`ANTHROPIC_MODEL`、`ANTHROPIC_DEFAULT_*_MODEL`、`OPENAI_API_KEY`、`BOOTSTRAP_OPENAI_API_KEY`，防止环境变量覆盖 Magpie 配置。
- 如冷启动时建过 `[model_providers.bootstrap]`，确认 `magpie codex` 生效后删掉该临时段。
- 已打开的 Agent 终端需重开后才会生效。

可选：让模型显示名按「provider 在前」展示：

```bash
magpie model name "$CODEX_MODEL_ID" 'provider · 模型显示名'
magpie model suffix codex own
magpie model suffix claude own
```

---

## 10. 验收、交接与日常统一维护

> **本节目标**：通过真实验收确认整机闭环可用，并给出一目了然的日常 4 步升级与回退方式。 ｜ **人工配合**：查阅脱敏交接报告，收尾标注为“待用户处理”的交互项。

### 10.1 整机端到端验收

先确认 [Zsh 验收](./Zsh.md#_11-验证) 通过（若第 3 节启用了代理，同步完成 [代理验收](./Proxy.md#_4-验收与交接)），再在新登录的 Zsh 中核对整套工具链、路径唯一性与持久化状态：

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

在 Magpie 中核对两次请求命中的 provider 与模型。任何连接失败、认证缺失或配额不足都必须作为待解决问题报告。

### 10.2 Agent 最终交接报告模板

完成全部步骤后，Agent 向机主输出一份简明脱敏报告，只包含：

- 系统、架构与设备定位（macOS 工作站 / Linux 服务器）
- `mise ls` 摘要与核心工具路径（确认 `claude`/`codex` 来源唯一且无 `bootstrap-node` 残留）
- 配置改动列表与仓库外备份路径
- 代理模式、订阅状态与后台服务代理继承情况
- Zsh、终端字体与持久化底座状态（Linux `Linger=yes` 或 macOS `launchd` / Keychain）
- Docker（及可选 Go）状态
- Magpie 运行方式、两个默认模型 ID 与双 CLI 冒烟测试结果
- 仍需机主人工处理的待办项（如浏览器登录、订阅导入、公钥登记）

### 10.3 日常统一升级与回退

采用 4 层收口后，日常维护只需记住下面 4 条命令：

```bash
# 1. 统一升级运行时与跨平台 CLI（node、pnpm、python、uv、fzf、zoxide、rg、jq、gh、codex）
mise self-update && mise up

# 2. 检查原生版 Claude Code 状态（原生版自动更新；Homebrew 版改用 brew upgrade --cask claude-code）
claude doctor

# 3. 升级 Magpie 网关
magpie update

# 4. 升级 OS 底座与 Oh My Zsh
# macOS: brew update && brew upgrade
# Ubuntu/Debian: sudo apt-get update && sudo apt-get upgrade -y
# Fedora: sudo dnf upgrade -y
omz update
```

需要锁定某工具版本时，把 `~/.config/mise/config.toml` 中对应的 `"latest"` 改为明确版本号再执行 `mise install`。

撤销某个 Agent 的 Magpie 接入：

```bash
magpie codex default
magpie claude default
```

确认 Agent 恢复后再决定是否 `magpie daemon stop`。从第 1 节备份恢复时只还原对应字段，不覆盖后来新增的设置，也不删除 Docker volume、SSH 密钥或项目目录。

安装命令与配置清单于 2026-12-03 核对；在新设备执行时以各软件当前官方文档与实际帮助为准。
