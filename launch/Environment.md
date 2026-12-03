# 新设备持久化配置（架构与执行手册）

> **还没把新机连上 Persona 或还没跑起引导 Agent？** 请先看 [新机冷启动（人工直接复制执行）](./Bootstrap.md)——里面包含 Persona 助手总控接管协议，以及纯净系统 3 分钟冷启动命令。Windows 原生环境见 [Windows 专区](./windows/index.md)。

本手册同时面向**审阅与决策的机主本人**和**执行初始化的 Agent / 自动化脚本**。在动手之前，先明确三件事：

1. **这台机器装什么**：按 macOS 工作站与 Linux 服务器各自采用平台包管理器和上游官方渠道；运行时基线为 **Node 24 LTS**、**Python 3.12**，**Go 按需启用**；**`mise` 退回可选多版本管理方案**，仅在需要项目级切换/锁版本/多机同构时启用。
2. **每个工具以后由谁更新**：每台机器上**每种工具只保留一个安装来源**，由对应渠道唯一负责升级，禁止多来源混装。
3. **哪些步骤需要本人操作**：遇到 `sudo` 密码、macOS 系统弹窗（Xcode CLT / Docker Desktop）、浏览器 OAuth 登录、SSH 密钥口令或凭据/订阅输入时暂停并交由人工处理，其余步骤可幂等自动推进与续跑。

---

## 1. 安装策略、复用与迁移原则

### 1.1 默认路线 vs 可选 `mise` 路线

|维度|默认路线（推荐大多数新机）|可选 `mise` 路线（按需启用）|
|:---|:---|:---|
|**macOS 工作站**|Homebrew（`launch/config/Brewfile`）管理底座、运行时（`node@24`、`python@3.12`、`pnpm`、`uv`）、通用 CLI、字体、`codex` cask 与按需 GUI；Claude Code 与 Magpie 走官方原生安装器|Homebrew 仅保留系统底座、字体与 GUI（Docker / Clash）；运行时与跨平台 CLI 交由 `launch/config/mise.toml` 统一管理|
|**Linux 服务器**|`apt`/`dnf` 装底座与 `rg`/`jq`；GitHub 官方源装 `gh`；NodeSource 装 Node 24；官方脚本装 `pnpm`、`uv`、`fzf`、`zoxide`、`codex`、`claude`、`magpie`；`python3` 用系统 3.12 或 `uv python install 3.12`|`apt`/`dnf` 装底座与编译链；运行时（Node 24 / Python 3.12 / Go）与跨平台 CLI（`pnpm`、`uv`、`fzf`、`zoxide`、`rg`、`jq`、`gh`）交由 `mise.toml` 统一管理|
|**适用场景**|长期单基线开发、偏爱平台原生包管理、减少额外中间层|**需要按项目目录自动切换多版本**（`.mise.toml` / `.nvmrc` / `.python-version`）、需要严格锁版本、或需要跨 macOS 与多台 Linux 服务器用一份清单复现|
|**日常升级**|`brew upgrade`（Mac）/ 系统包管理器（Linux）+ 各官方独立安装器|`mise self-update && mise up` + OS 底座 + 官方热更新组件|

### 1.2 已有安装如何复用，何时需要迁移？

动手前先做只读盘点，遵循**“先复用、不盲拆；有冲突再迁移”**：

- **优先复用**：如果机器上已有健康的安装且满足版本基线（如已有 `nvm` / `fnm` / `pyenv` / `conda` / Homebrew `node` / 官方原生 `claude` 或 `codex`），**默认直接复用现状**，只需在交接报告中如实登记其实际来源与更新方式，不强制卸载重装。
- **满足以下任一条件时再执行迁移**：
  1. **低于版本基线**：如 Node `< 22`（无法兼容现代工具链或基线 24）、`fzf < 0.48`（不支持 `fzf --zsh`）、Python 缺 3.12。
  2. **多来源冲突**：`which -a <tool>` 出现多份不同来源的同名命令（例如冷启动留下的 `~/.local/bootstrap-node`、`npm -g` 与原生二进制并存）。
  3. **多版本诉求出现**：从单版本环境升级为多项目并存，决定引入 `mise` 统一托管运行时。
  4. **旧渠道失效或不便维护**：如手工下载散装二进制、过期的老式脚本安装。
- **标准迁移顺序（先立后破）**：备份配置 → 安装目标唯一来源 → 新终端校验 `which -a` 首个命中与版本号 → 卸载旧来源或移除旧目录（**保留** `~/.claude`、`~/.codex`、`~/.ssh`、`~/.gitconfig` 等用户数据与凭据目录）。

---

## 2. 完整工具清单与更新责任

每台机器对同一工具**只选择一个来源**；可选组件在执行前明确开关状态。

|类别|工具 / 组件|macOS 默认来源|Linux 默认来源|可选 `mise` 替代|是否可选|由谁更新|如何验收|
|:---|:---|:---|:---|:---|:---|:---|:---|
|**底座工具**|`git`、`git-lfs`、`zsh`、`tmux`、`curl`、`wget`、`tree`、`htop`、`rsync`、编译链|Xcode CLT + `brew install`（`zsh` 用系统自带）|`apt-get` / `dnf`（含 `build-essential` 或 `gcc`）|不交 `mise`|必装|OS 更新 / `brew upgrade` / `apt`/`dnf`|`git --version && tmux -V && zsh --version`|
|**运行时**|Node.js 24 LTS|`brew install node@24`（keg-only）|NodeSource `setup_24.x` + `apt`/`dnf`（无代理用 `npmmirror`）|`node = "24"`|必装|Homebrew / NodeSource / `mise`|`node -v`（主版本 `v24`）|
|**运行时**|`pnpm`|`brew install pnpm`（独立二进制，不拉取多余 `node`）|`curl -fsSL https://get.pnpm.io/install.sh \| sh -`|`pnpm = "latest"`|必装|Homebrew / `pnpm self-update` / `mise`|`pnpm -v`|
|**运行时**|Python 3.12|`brew install python@3.12`|Ubuntu 24.04 自带 3.12；其他发行版用 `uv python install 3.12`|`python = "3.12"`|必装|Homebrew / OS / `uv` / `mise`|`python3 --version`（`3.12.x`）|
|**运行时**|`uv`|`brew install uv`|`curl -LsSf https://astral.sh/uv/install.sh \| sh`|`uv = "latest"`|必装|Homebrew / `uv self update` / `mise`|`uv --version`|
|**运行时**|Go 工具链|`brew install go`|官方 tarball（`go.dev/dl` → `/usr/local/go`）|`go = "latest"`|**可选（按需）**|Homebrew / 官方 tarball / `mise`|`go version`|
|**通用 CLI**|`fzf`（需 `>= 0.48`）|`brew install fzf`|官方 Git 仓库 `~/.fzf/install --bin`（避开 Ubuntu 旧版 apt）|`fzf = "latest"`|必装|Homebrew / `~/.fzf` `git pull` / `mise`|`fzf --version`（`>= 0.48`）|
|**通用 CLI**|`zoxide`|`brew install zoxide`|`curl -sSfL https://raw.githubusercontent.com/ajeetdsouza/zoxide/main/install.sh \| sh`|`zoxide = "latest"`|必装|Homebrew / 重跑安装脚本 / `mise`|`zoxide --version`|
|**通用 CLI**|`ripgrep`（`rg`）、`jq`|`brew install ripgrep jq`|`apt-get` / `dnf install ripgrep jq`|`ripgrep`、`jq`|必装|Homebrew / `apt`/`dnf` / `mise`|`rg --version && jq --version`|
|**通用 CLI**|GitHub CLI（`gh`）|`brew install gh`|GitHub 官方 `apt` / `dnf` 源|`gh = "latest"`|推荐（授权**可选**）|Homebrew / `apt`/`dnf` / `mise`|`gh --version`；授权看 `gh auth status`|
|**Zsh 生态**|Oh My Zsh + Powerlevel10k + 3 插件|官方 `install.sh` + Git 克隆至 `~/.oh-my-zsh/custom/`|同左（与运行时渠道完全解耦）|不交 `mise`|必装|`omz update` + 自定义目录 `git pull`|`zsh -n ~/.zshrc` + `whence -w p10k`|
|**字体**|`MesloLGS NF`（Nerd Font）|`brew install --cask font-meslo-lg-nerd-font`|Linux 桌面下载至 `~/.local/share/fonts` + `fc-cache`|不交 `mise`|仅显示终端侧必装|Homebrew / 手动更新字体|终端图标与 Powerlevel10k 提示符无乱码|
|**AI CLI**|Codex CLI|默认 `brew install --cask codex`（备选官方独立脚本）|默认 `curl -fsSL https://chatgpt.com/codex/install.sh \| sh`（无代理兜底 `npm -g`）|可选 `codex = "latest"`（`aqua:openai/codex`）|必装（单来源）|见第 2.1 节对照表|`which -a codex` 唯一 + `codex --version` + 真实请求|
|**AI CLI**|Claude Code|默认 `curl -fsSL https://claude.ai/install.sh \| bash`（备选 `brew install --cask claude-code`）|默认 `curl -fsSL https://claude.ai/install.sh \| bash`（无代理兜底 `npm -g`）|不推荐（原生更佳）|必装（单来源）|见第 2.1 节对照表|`which -a claude` 唯一 + `claude doctor` + 真实请求|
|**容器**|Docker + Compose|`brew install --cask docker-desktop`|Docker 官方 `apt` / `dnf` 源（Docker Engine）|不交 `mise`|**可选**|Docker Desktop 自更新 / `apt`/`dnf`|`docker compose version` + `docker run --rm hello-world`|
|**模型网关**|Magpie|`curl -fsSL https://usemagpie.ai/install.sh \| sh`|无图形服务器加 `-s -- --tui`|不交 `mise`|**可选**|`magpie update`|`magpie daemon status` + `127.0.0.1:3425` + 真实请求|
|**代理**|Clash Verge Rev / Mihomo|`brew install --cask clash-verge-rev`|官方发布二进制至 `~/.local/bin/mihomo` + `systemd --user`|不交 `mise`|**可选**（直连 `4/4` 跳过）|客户端自更新 / 替换官方二进制|[Proxy.md 第 4 节](./Proxy.md#_4-验收与交接)|

### 2.1 Codex 与 Claude Code：命令入口、实际二进制与版本管理者

排查“版本不生效”或“升级完还是旧版”时，必须分清三层结构：**命令入口**（`PATH` 找到的软链/包装脚本）、**实际二进制**（磁盘上真正执行的程序）与**版本管理者**（谁负责替换和升级它）。

|工具与选定渠道|命令入口（`command -v`）|实际二进制位置|版本管理者与升级命令|单机约束|
|:---|:---|:---|:---|:---|
|**Codex · macOS Homebrew Cask**（macOS 默认）|`$HOMEBREW_PREFIX/bin/codex`（软链）|`$HOMEBREW_PREFIX/Caskroom/codex/<ver>/bin/codex`|**Homebrew**（无后台自更新）：`brew upgrade --cask codex`|同时自动生成 `zsh` 补全；切此渠道前删旧 npm / 独立版|
|**Codex · 官方独立安装器**（Linux 默认 / Mac 备选）|`~/.local/bin/codex`（软链）|`~/.codex/packages/standalone/current/bin/codex`（指向 `releases/<ver>`）|**Codex 独立安装器**（支持内置自更新或重跑 `https://chatgpt.com/codex/install.sh`）|不依赖 Node；切此渠道前移除 Homebrew / npm 副本|
|**Codex · npm 全局包**（无代理镜像兜底）|`<npm prefix>/bin/codex`（Node 包装入口）|`node_modules/@openai/codex` 内对应平台原生二进制|**npm**：`npm install -g @openai/codex@latest`|需与正式 Node 24 绑定；打通外网后可切回官方独立版或 Homebrew|
|**Codex · `mise`**（仅启用 `mise` 且显式接管时）|`~/.local/share/mise/shims/codex`（shim）|`~/.local/share/mise/installs/codex/<ver>/...`|**`mise`**（`aqua:openai/codex`）：`mise up codex`|与前三种互斥，禁止共存|
|**Claude Code · 官方原生安装器**（macOS & Linux 默认）|`~/.local/bin/claude`（软链）|`~/.local/share/claude/versions/<ver>`|**Claude Code 内置自更新**（后台自动更新，手工用 `claude update`）|官方首选、无需 Node；严禁使用 `sudo` 运行 `install.sh`|
|**Claude Code · macOS Homebrew Cask**（Mac 备选）|`$HOMEBREW_PREFIX/bin/claude`（软链）|`$HOMEBREW_PREFIX/Caskroom/claude-code/<ver>/claude`|**Homebrew**（不后台自更新）：`brew upgrade --cask claude-code`|适合希望把全部更新统一收口在 `brew upgrade` 的 Mac 工作站|
|**Claude Code · npm 全局包**（仅无代理冷启动兜底）|`<bootstrap-node 或 npm prefix>/bin/claude`|依赖 Node 22+ 运行|**npm**：`npm install -g @anthropic-ai/claude-code@latest`|外网恢复后建议切回官方原生版并删掉 `~/.local/bootstrap-node`|

> 核验三层归属的通用命令：`which -a codex claude` 查看是否有多个入口；`ls -la "$(command -v codex)" "$(command -v claude)"`（Linux 可用 `readlink -f`）确认实际二进制指向。

---

## 3. 执行路线图与人工介入点

|阶段|动作|是否可选|需人工操作？|
|:---|:---|:---|:---|
|**1. 盘点与备份**|只读检查系统、已有工具、外网 `4/4` 连通性；备份旧配置到仓库外|必选|确认缺失参数与可选开关|
|**2. OS 底座与平台包管理器**|安装编译链、`git`、`zsh`、`tmux` 等；macOS 装 Xcode CLT + Homebrew|必选|Linux 需 `sudo`；macOS 需点选 Xcode 弹窗|
|**3. 外网分流与按需代理**|`4/4` 直连可达则跳过；不可达时配已有代理或部署 Clash / Mihomo|**可选**|仅在直连不通且需导入订阅时提供订阅 URL|
|**4. Git、SSH 与全局忽略**|配置姓名/邮箱、`.gitignore_global`、`ed25519` 密钥与保活|**可选**|设置 SSH 密钥口令并在 Git 平台登记公钥|
|**5. 运行时与通用 CLI**|默认走平台渠道（macOS Homebrew / Linux 官方源）；勾选 `--with-mise` 时改走 `mise.toml`|必选（Go **可选**）|Linux 装 NodeSource/`gh` 需 `sudo`|
|**6. Zsh 生态与 PATH**|按 [Zsh.md](./Zsh.md) 装 Oh My Zsh + P10k + 插件 + 字体，按是否启用 `mise` 写 PATH|必选|字体需在显示终端侧安装与启用|
|**7. AI CLI 收口与 `gh` 授权**|确保 `codex` 与 `claude` 来源唯一，清理 `~/.local/bootstrap-node`，按需授权 `gh`|`gh` 授权**可选**|`gh auth login` 需浏览器确认|
|**8. Docker 容器环境**|Linux 装 Docker Engine；macOS 装 Docker Desktop|**可选**|Linux 需 `sudo`；macOS 首次启动需系统弹窗确认|
|**9. 持久化运行底座**|Linux `linger` + `environment.d` + `tmux`；macOS Keychain + `launchd`|必选|Linux `enable-linger` 需 `sudo`；Mac Keychain 可能输口令|
|**10. Magpie 模型网关**|安装 daemon、接入 provider、绑定默认模型并清理冷启动变量|**可选**|输入 API Key / 订阅登录 / 备份口令|
|**11. 四维验收与脱敏交接**|分 4 维度逐项标状态，输出无凭据交接报告|必选|处理标为「待人工操作」的交互项|

---

## 4. 初始化自动化脚本设计说明

本轮交付文档与声明式配置示例（`launch/config/Brewfile`、`launch/config/mise.toml`、`launch/config/p10k.zsh.part-*`）。后续将本手册封装为自动化脚本（如 `scripts/init-machine.sh`）时，必须遵守以下设计契约：

### 4.1 可选开关与运行模式

- **渠道开关**：默认走平台原生渠道；显式传入 `--with-mise` 时，由 `mise` 接管运行时与跨平台 CLI，并跳过对应平台包管理器中的重复条目。
- **独立可选功能开关**：
  - `--with-git-ssh` / `--skip-git-ssh`
  - `--with-gh-auth` / `--skip-gh-auth`
  - `--with-docker` / `--skip-docker`
  - `--with-go` / `--skip-go`
  - `--with-magpie` / `--skip-magpie`
  - `--with-proxy` / `--skip-proxy`（默认根据第 1 阶段 `4/4` 探针自动决定）
- **运行模式**：`--plan`（仅盘点并打印安装计划，不改动任何文件）、默认执行、`--resume`（从上次暂停处续跑）、`--from <step>`（从指定步骤重跑）。

### 4.2 七步执行流水线

1. **只读盘点**：探测 OS、架构、`sudo` 能力、外网 `4/4` 可达性、`which -a` 全部目标命令路径、现有版本管理器（`brew`/`mise`/`nvm`/`pyenv`/`conda`）与 `~/.local/bootstrap-node` 状态。
2. **显示安装计划**：按盘点结果与开关输出三列计划——**复用现有**、**将安装/迁移**、**按选项跳过**，并提前高亮需要本人介入的步骤清单。
3. **仓库外备份**：将既有 Shell、Git、SSH、`tmux`、`mise`、Codex、Claude 配置复制到 `~/.config/life-note/backups/<YYYYMMDD-HHMMSS>/`（目录 `700`，敏感文件 `600`），绝不写入仓库目录。
4. **单渠道安装**：按平台与 `--with-mise` 开关调用唯一选定渠道；若工具已满足基线且无冲突则跳过安装，避免破坏现有可用环境。
5. **幂等合并配置**：所有对 `.zshenv`、`.zprofile`、`.zshrc`、`.ssh/config`、`proxy.env`、`.gitignore_global` 的写入一律使用成对边界注释（如 `# >>> life-note path >>>` ... `# <<< life-note path <<<`）做原地替换或追加，重复执行结果完全一致。
6. **人工断点暂停与续跑**：
   - 脚本在 `~/.config/life-note/state.json`（权限 `600`）中记录各步骤状态（`done` / `waiting_human` / `skipped` / `failed`）与实际安装渠道，**绝不写入任何密钥、Token 或订阅 URL**。
   - 遇到 **`sudo` 密码、macOS 系统弹窗（Xcode CLT / Docker Desktop）、浏览器登录（`gh` / ChatGPT / Claude）、SSH 密钥口令或凭据输入**时，将该步骤记为 `waiting_human`，打印清晰的暂停提示（要做什么、如何验证已完成、完成后运行 `--resume` 即可从当前步骤继续），且允许用户选择跳过该步骤继续后续无依赖项。
7. **四维验收与脱敏交接**：调用第 11 节验收逻辑，生成严格脱敏的终端摘要报告。

---

## 5. 环境探测、参数确认与配置备份

> **本节目标**：摸清机器现状、决定是否需要代理与是否复用已有工具，并在仓库外完成安全备份。 ｜ **人工配合**：确认缺失参数与可选开关。

### 5.1 待确认参数表

|参数|用途|默认策略|
|:---|:---|:---|
|`DEVICE_ROLE`（macOS 工作站 / Linux 服务器）|决定桌面工具 vs 服务端持久化项|按系统自动推断，可显式覆盖|
|`USE_MISE`（`false` / `true`）|决定运行时走平台原生渠道还是 `mise`|默认 `false`；需多版本切换/锁版本/多机复现时设为 `true`|
|`NETWORK_MODE`（`direct` / `existing_proxy` / `subscription` / `mirror`）|决定是否跳过代理配置与是否启用国内镜像|由下方 `4/4` 探针自动判定，全通默认 `direct`|
|`GIT_USER_NAME`、`GIT_USER_EMAIL`|Git 提交身份（若启用 Git/SSH）|优先复用已有值，缺失问用户|
|`CODEX_CHANNEL` / `CLAUDE_CHANNEL`|单机唯一 AI CLI 渠道|macOS 默认 `brew-cask` / `native`；Linux 默认 `native` / `native`|
|可选开关（Git/SSH、`gh` 登录、Docker、Go、Magpie、代理）|按机器定位裁剪组件|每项独立可选，未启用标记为「按选项跳过」|

### 5.2 只读盘点与网络可达性探测

先采集系统、已有工具多路径冲突、版本管理器与 4 站点网络连通性（注意：**此探测仅说明网络层可达，不代表模型授权或真实请求成功**）：

```bash
uname -s
uname -m
id -un
printf 'SHELL=%s\n' "$SHELL"
[ -f /etc/os-release ] && cat /etc/os-release
printf 'PROXY_ENV=%s\n' "${HTTPS_PROXY:-${https_proxy:-none}}"
[ -d "$HOME/.local/bootstrap-node" ] && printf 'BOOTSTRAP_NODE=present\n' || printf 'BOOTSTRAP_NODE=absent\n'
for tool in brew zsh git git-lfs ssh curl wget tmux tree htop rsync mise nvm node pnpm python3 uv fzf zoxide rg jq gh go docker codex claude magpie; do
  paths="$(which -a "$tool" 2>/dev/null | tr '\n' ' ' || true)"
  printf '%-10s %s\n' "$tool" "${paths:-missing}"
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

### 5.3 仓库外配置备份

修改任何配置前，将现有配置文件备份到仓库外（目录 `700`，敏感文件 `600`）：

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

## 6. OS 底座、按需代理与 Git / SSH

> **本节目标**：打牢平台底座，仅在直连受限时配代理，并按需完成 Git 与 SSH 配置。 ｜ **人工配合**：Linux 需 `sudo`；macOS 可能触发 Xcode 弹窗；SSH 密钥需输口令并登记公钥。

### 6.1 安装平台底座工具（仅执行匹配分支）

#### macOS

1. 确认 Xcode Command Line Tools 已就绪（未安装时执行 `xcode-select --install` 并等待系统弹窗完成）：

```bash
xcode-select -p
```

2. 安装 [Homebrew](https://brew.sh/)（直连 GitHub 受限时，先完成第 6.2 节代理配置再执行）：

```bash
if ! command -v brew >/dev/null 2>&1 && [ ! -x /opt/homebrew/bin/brew ] && [ ! -x /usr/local/bin/brew ]; then
  /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
fi
if [ -x /opt/homebrew/bin/brew ]; then
  eval "$(/opt/homebrew/bin/brew shellenv)"
elif [ -x /usr/local/bin/brew ]; then
  eval "$(/usr/local/bin/brew shellenv)"
fi
```

3. 幂等将 `brew shellenv` 写入 `~/.zprofile`，并安装底座包（严禁使用 `sudo brew install`）：

```bash
touch "$HOME/.zprofile"
if ! grep -q '# >>> life-note homebrew >>>' "$HOME/.zprofile"; then
cat >> "$HOME/.zprofile" <<'EOF_BREW_ZPROFILE'

# >>> life-note homebrew >>>
if [ -x /opt/homebrew/bin/brew ]; then
  eval "$(/opt/homebrew/bin/brew shellenv)"
elif [ -x /usr/local/bin/brew ]; then
  eval "$(/usr/local/bin/brew shellenv)"
fi
# <<< life-note homebrew <<<
EOF_BREW_ZPROFILE
fi
brew install git git-lfs wget tmux tree htop rsync pkgconf
```

#### Ubuntu / Debian

```bash
sudo apt-get update
sudo apt-get install -y \
  ca-certificates curl wget git git-lfs openssh-client zsh \
  tmux tree htop rsync vim ripgrep jq python3 python3-venv \
  build-essential pkg-config gzip unzip gnupg
```

#### Fedora

```bash
sudo dnf install -y \
  ca-certificates curl wget git git-lfs openssh-clients zsh \
  tmux tree htop rsync vim ripgrep jq python3 \
  gcc gcc-c++ make pkgconf-pkg-config gzip unzip
```

其他 Linux 发行版按 `/etc/os-release` 选用自身包管理器，不混用 Ubuntu 仓库源。

### 6.2 外网分流与按需代理（可选）

根据第 5.2 节的 `NET_REACHABLE` 结果分流：

- **直连 `4/4` 可达（`direct`）**：**跳过 [Proxy.md](./Proxy.md)**，不安装 Clash / Mihomo，不写代理文件。
- **直连不通但有已有代理（`existing_proxy`）**：按 [Proxy.md 第 3 节](./Proxy.md#_3-连接终端、后台服务、magpie-与-docker) 持久化代理变量后复测。
- **直连不通且需导入订阅（`subscription`）**：按 [Proxy.md](./Proxy.md) 部署 Clash Verge Rev（桌面）或 Mihomo + `systemd --user`（Linux 服务器）。
- **暂时无代理（`mirror`）**：跳过代理，后续步骤显式使用国内镜像，强依赖外网项在验收报告中标为 `待人工操作`。

### 6.3 Git、SSH 与全局忽略（可选）

先检查是否已有 Git 身份，不从登录名猜测：

```bash
git config --global --get user.name || true
git config --global --get user.email || true
```

缺失时写入用户确认的值并初始化 `git-lfs` 与全局忽略：

```bash
: "${GIT_USER_NAME:?先设置用户提供的 Git 姓名}"
: "${GIT_USER_EMAIL:?先设置用户提供的 Git 邮箱}"
git config --global user.name "$GIT_USER_NAME"
git config --global user.email "$GIT_USER_EMAIL"
git config --global init.defaultBranch main
git lfs install

touch "$HOME/.gitignore_global"
for pattern in '**/.claude/settings.local.json' '.DS_Store' '*.swp'; do
  grep -qxF "$pattern" "$HOME/.gitignore_global" || printf '%s\n' "$pattern" >> "$HOME/.gitignore_global"
done
git config --global core.excludesfile "$HOME/.gitignore_global"
```

若本机尚无 `ed25519` 密钥，暂停交由用户交互生成并设置口令（不覆盖已有私钥）：

```bash
if [ ! -e "$HOME/.ssh/id_ed25519" ]; then
  ssh-keygen -t ed25519 -C "$GIT_USER_EMAIL"
fi
```

幂等追加 SSH 保活配置（macOS 自动开启 `UseKeychain`）：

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

将 `~/.ssh/id_ed25519.pub` 登记到 GitHub / 公司 Git 平台后，在第 11 节用 `git ls-remote <仓库地址>` 验收。

---

## 7. 安装运行时、通用 CLI 与 Zsh 环境

> **本节目标**：按默认平台渠道（或可选 `mise` 路线）装齐 Node 24、Python 3.12、`pnpm`、`uv`、常用 CLI 与 Zsh 生态，保证单来源不混装。 ｜ **人工配合**：Linux 添加官方仓库需 `sudo`；字体安装在显示终端侧。

### 7.1 路线 A：默认平台原生渠道（`USE_MISE=false`）

#### macOS（Homebrew + `launch/config/Brewfile`）

直接用 Homebrew 安装运行时、通用 CLI 与 Nerd Font（也可直接执行 `brew bundle --file=launch/config/Brewfile` 一次拉齐）：

```bash
brew install node@24 python@3.12 pnpm uv fzf zoxide ripgrep jq gh
brew install --cask font-meslo-lg-nerd-font
# 按需启用 Go：
# brew install go
```

> **重要 PATH 说明（上游实测）**：Homebrew 的 `node@24` 是 **keg-only**（不会自动链接到 `$HOMEBREW_PREFIX/bin`），必须把 `$HOMEBREW_PREFIX/opt/node@24/bin` 加入 `PATH`；同时把 `$HOMEBREW_PREFIX/opt/python@3.12/libexec/bin` 放在 `$HOMEBREW_PREFIX/bin` 之前，确保默认 `python3` 固定为 `3.12`；`pnpm` 为独立二进制，不会额外拉取其他版本的 `node`。这些路径均已在 [Zsh.md 第 8 节](./Zsh.md#_8-写入-zshenv-与-zshrc-按是否启用-mise-分流-path) 的默认模板中配齐。

临时在当前终端加载上述路径并核对：

```bash
brew_prefix="$(brew --prefix)"
export PATH="$brew_prefix/opt/node@24/bin:$brew_prefix/opt/python@3.12/libexec/bin:$brew_prefix/bin:$PATH"
node -v && pnpm -v && python3 --version && uv --version
fzf --version && zoxide --version && rg --version | head -n 1 && jq --version && gh --version | head -n 1
```

#### Linux（各工具上游官方渠道）

1. **Node.js 24 LTS（NodeSource 官方仓库）**：

Ubuntu / Debian：

```bash
curl -fsSL https://deb.nodesource.com/setup_24.x | sudo -E bash -
sudo apt-get install -y nodejs
```

Fedora：

```bash
curl -fsSL https://rpm.nodesource.com/setup_24.x | sudo bash -
sudo dnf install -y nodejs
```

> 纯无代理且无法访问 NodeSource 时，可从 `https://npmmirror.com/mirrors/node/latest-v24.x/` 下载正式 tarball 解压至 `$HOME/.local/node-24` 并加入 PATH，或启用下文路线 B 的 `mise` 配合 `MISE_NODE_MIRROR_URL`。

2. **`pnpm` 与 `uv`（上游官方独立安装器）**，并确保 Python 3.12 基线：

```bash
curl -fsSL https://get.pnpm.io/install.sh | sh -
curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$HOME/.local/share/pnpm:$PATH"
# Ubuntu 24.04 系统自带 Python 3.12；若发行版默认版本非 3.12，用 uv 补齐：
python3 --version | grep -q '3\.12\.' || uv python install 3.12
```

3. **`fzf`（`>= 0.48`）与 `zoxide`（上游官方安装渠道）**：

```bash
# 官方 fzf 仅装二进制到 ~/.fzf/bin（--bin 不修改 ~/.zshrc，由 Zsh.md 统一集成）
if [ ! -d "$HOME/.fzf" ]; then
  git clone --depth 1 https://github.com/junegunn/fzf.git "$HOME/.fzf"
fi
"$HOME/.fzf/install" --bin

# 官方 zoxide 安装到 ~/.local/bin/zoxide
curl -sSfL https://raw.githubusercontent.com/ajeetdsouza/zoxide/main/install.sh | sh
```

4. **GitHub CLI（`gh`，GitHub 官方仓库）**：

Ubuntu / Debian：

```bash
sudo mkdir -p -m 755 /etc/apt/keyrings
curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg \
  | sudo tee /etc/apt/keyrings/githubcli-archive-keyring.gpg >/dev/null
sudo chmod go+r /etc/apt/keyrings/githubcli-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" \
  | sudo tee /etc/apt/sources.list.d/github-cli.list >/dev/null
sudo apt-get update && sudo apt-get install -y gh
```

Fedora：

```bash
sudo dnf install -y 'dnf-command(config-manager)'
sudo dnf config-manager --add-repo https://cli.github.com/packages/rpm/gh-cli.repo
sudo dnf install -y gh
```

5. **Go 工具链（可选，按需启用）**：从 [go.dev/dl](https://go.dev/dl/) 下载当前架构的 Linux 官方 tarball 解压至 `/usr/local/go`（`sudo rm -rf /usr/local/go && sudo tar -C /usr/local -xzf go*.linux-*.tar.gz`），将 `/usr/local/go/bin` 与 `$HOME/go/bin` 加入 PATH；国内网络按需执行 `go env -w GOPROXY=https://goproxy.cn,direct`。

### 7.2 路线 B：可选 `mise` 多版本方案（`USE_MISE=true`）

仅当本机需要**按项目目录自动切换多版本、锁定精确版本、或跨多机复现同一工具清单**时启用本节；已由 `mise` 接管的运行时与 CLI 不要再通过 Homebrew / NodeSource 重复安装。

```bash
# macOS 也可改用 brew install mise（二选一不混装）
if ! command -v mise >/dev/null 2>&1 && [ ! -x "$HOME/.local/bin/mise" ]; then
  curl -fsSL https://mise.run | sh
fi
export PATH="$HOME/.local/bin:$HOME/.local/share/mise/shims:$PATH"
mkdir -p "$HOME/.config/mise"
if [ ! -e "$HOME/.config/mise/config.toml" ]; then
  cp launch/config/mise.toml "$HOME/.config/mise/config.toml"
fi
```

> 无代理模式启用 `mise` 时，可先导出 `export MISE_NODE_MIRROR_URL="https://npmmirror.com/mirrors/node/"`、`export npm_config_registry="https://registry.npmmirror.com"` 和 `export UV_DEFAULT_INDEX="https://pypi.tuna.tsinghua.edu.cn/simple"`。

安装并核对（如需 Go，在 `~/.config/mise/config.toml` 取消 `# go = "latest"` 注释或执行 `mise use -g go@latest`）：

```bash
mise install
mise ls
```

### 7.3 配置 Zsh 生态与交互/非交互 PATH

执行 [Zsh 环境配置](./Zsh.md) 完成 Oh My Zsh、Powerlevel10k（仓库配套「海上生明月」`.p10k.zsh`）、3 个插件、Nerd Font 与 PATH 写入。Zsh 配置与运行时来源**完全解耦**，请按是否启用 `mise` 选择 [Zsh.md 第 8 节](./Zsh.md#_8-写入-zshenv-与-zshrc-按是否启用-mise-分流-path) 中对应的 `.zshenv` 模板。

---

## 8. 正式安装 Codex 与 Claude Code、收口单来源并授权 `gh`

> **本节目标**：按每台机器唯一选定的官方渠道安装或复用 `codex` 与 `claude`，清理冷启动临时目录，并按需完成 `gh` 登录。 ｜ **人工配合**：`gh auth login` 需浏览器确认。

### 8.1 安装 Codex CLI（单机只选一种渠道）

- **macOS 默认（Homebrew Cask）**：

```bash
brew install --cask codex
```

- **Linux 默认（官方独立安装器，macOS 如偏好自更新亦可选此项）**：

```bash
curl -fsSL https://chatgpt.com/codex/install.sh | sh
```

- **仅在无代理且直连受限时兜底（npm 全局包）**：在正式 Node 24 环境下执行 `npm install -g --registry=https://registry.npmmirror.com @openai/codex@latest`；若启用 `mise` 且希望由 `mise` 锁版本，可改为 `mise use -g codex@latest`。

### 8.2 安装 Claude Code（单机只选一种渠道）

- **macOS 与 Linux 默认（官方原生安装器，支持后台自动更新；严禁加 `sudo`）**：

```bash
curl -fsSL https://claude.ai/install.sh | bash
```

- **macOS 备选（Homebrew Cask，偏好统一用 `brew upgrade` 控版本时）**：

```bash
brew install --cask claude-code
```

- **仅在纯无代理网络过渡**：在正式 Node 24 环境下用 `npmmirror` 安装 `@anthropic-ai/claude-code@latest`，待外网可用后切回官方原生版并卸载 npm 全局包。

### 8.3 确认单来源并清理冷启动临时 Node

核验三层路径，确认 `codex` 与 `claude` 各自仅有一个生效入口、且均不再指向 `~/.local/bootstrap-node`：

```bash
which -a codex || true
which -a claude || true
ls -la "$(command -v codex)" "$(command -v claude)" 2>/dev/null || true
```

确认无冲突后再移除冷启动阶段的临时目录（若正在使用冷启动会话，删除后不影响当前进程，重开终端自动切至正式版）：

```bash
if [ -d "$HOME/.local/bootstrap-node" ]; then
  rm -rf "$HOME/.local/bootstrap-node"
fi
```

### 8.4 GitHub CLI 授权（可选）

如需提 Issue / PR 或让 `gh` 托管 HTTPS Git 凭据，暂停交由用户完成浏览器登录：

```bash
gh auth status || gh auth login
gh auth setup-git
```

---

## 9. Docker 容器环境（可选）与持久化底座

> **本节目标**：按需部署 Docker，并补齐 Linux 服务器或 macOS 工作站的持久化运行机制。 ｜ **人工配合**：Linux 需 `sudo`；macOS 首次打开 Docker Desktop 需系统确认。

### 9.1 Docker 与 Compose（可选）

已有 Docker、Podman 或 containerd 时先确认用途，不自动卸载。

#### Ubuntu / Debian（Docker Engine）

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

#### Fedora（Docker Engine）

```bash
sudo curl -fsSL https://download.docker.com/linux/fedora/docker-ce.repo \
  -o /etc/yum.repos.d/docker-ce.repo
sudo dnf install -y docker-ce docker-ce-cli containerd.io \
  docker-buildx-plugin docker-compose-plugin
sudo systemctl enable --now docker
```

Linux 安装后：若第 6.2 节启用了代理，再按 [Proxy.md 的 Linux Docker 代理配置](./Proxy.md#linux-docker-engine) 设置 daemon 代理（`direct` 模式跳过）。默认以 `sudo docker` 使用；若需免 `sudo`，按 [Linux post-install](https://docs.docker.com/engine/install/linux-postinstall/) 加入 `docker` 组，绝不放宽 socket 权限。

#### macOS（Docker Desktop）

```bash
brew install --cask docker-desktop
open -a Docker
```

等待用户确认首次启动弹窗后，若启用了代理再按 [macOS Docker Desktop 代理配置](./Proxy.md#macos-docker-desktop) 勾选系统代理（`direct` 模式跳过）。

### 9.2 Linux 持久服务器底座

1. **开启 `linger`**（避免退出 SSH 后 `systemd --user` 下的 Mihomo、Magpie 被回收）：

```bash
sudo loginctl enable-linger "$USER"
loginctl show-user "$USER" -p Linger
```

2. **后台服务环境变量**：若启用了代理，确认已落盘 [Proxy.md 的 environment.d 配置](./Proxy.md#linux-systemd-用户服务环境变量) 并执行 `systemctl --user daemon-reload`。
3. **非交互 PATH 兜底**：确认 `~/.zshenv`（由 [Zsh.md](./Zsh.md) 维护）已覆盖当前选定渠道的二进制路径，保证 `ssh host 'cmd'` 与后台任务均可解析。
4. **`tmux` 长会话持久化**：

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

### 9.3 macOS 持久工作站底座

1. **Shell 初始化对齐**：确认 `~/.zprofile` 含 `brew shellenv`，`~/.zshenv` 含对应渠道 PATH，`~/.zshrc` 加载 Zsh 生态与按需 `proxy.env`。
2. **SSH 密钥托管进 Keychain**（重启后无需反复输口令）：

```bash
[ -f "$HOME/.ssh/id_ed25519" ] && ssh-add --apple-use-keychain "$HOME/.ssh/id_ed25519"
```

3. **常驻服务与防休眠**：按需开启 Clash Verge Rev 开机自启；Magpie 通过第 10 节注册 `launchd` 服务；执行长任务或充当远端节点时使用 `caffeinate -dimsu`。

---

## 10. 安装并接入 Magpie 网关（可选）

> **本节目标**：按需安装 [yetone/magpie](https://github.com/yetone/magpie) 统一管理模型 Provider 与双 CLI 绑定，并清理冷启动临时变量。 ｜ **人工配合**：输入 API Key / 订阅登录 / 备份口令。

### 10.1 安装与注册守护服务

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

若第 6.2 节启用了代理，先按 [Proxy.md 的 Magpie 后台服务配置](./Proxy.md#magpie-后台服务) 配置代理（`direct` 模式跳过）。本机查看登录地址请运行 `magpie daemon status`，**严禁将带 key 的 Web URL 写入仓库、日志或交接报告**。

### 10.2 接入 Provider（三选一）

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

### 10.3 绑定双 CLI 默认模型并清理冷启动变量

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

---

## 11. 四维验收、脱敏交接与日常升级

> **本节目标**：按四大维度逐项验收并明确标注状态，禁止把网络可达或 `--version` 混同为真实可用。 ｜ **人工配合**：查阅脱敏报告并收尾标为「待人工操作」的项目。

### 11.1 四维验收清单

每项检查结果必须且仅能归类为四种状态：**`通过`** / **`按选项跳过`** / **`待人工操作`** / **`失败`**。

#### 维度 1：命令来源与版本

确认所有已启用工具版本满足基线，且 `codex` / `claude` 来源唯一、无 `bootstrap-node` 残留：

```bash
zsh -lic 'for t in zsh git tmux node pnpm python3 uv fzf zoxide rg jq gh go docker codex claude magpie mise; do printf "%-8s " "$t"; command -v "$t" || printf "missing\n"; done'
zsh -lic 'node -v; pnpm -v; python3 --version; uv --version; fzf --version; zoxide --version; rg --version | head -n 1; jq --version; gh --version | head -n 1; codex --version; claude --version'
zsh -lic 'which -a codex; which -a claude; ls -la "$(command -v codex)" "$(command -v claude)"'
claude doctor
test ! -d "$HOME/.local/bootstrap-node" && echo "bootstrap-node 已清理"
```

#### 维度 2：Shell 与服务持久化

分别验证**非交互 Shell（`zsh -c`）**与**交互登录 Shell（`zsh -lic`）**、Zsh 配置语法以及后台常驻服务：

```bash
zsh -n "$HOME/.zshenv" && zsh -n "$HOME/.zshrc" && zsh -n "$HOME/.p10k.zsh"
zsh -c 'command -v node && command -v python3 && command -v uv && command -v codex && command -v claude'
zsh -lic 'print -r -- "$ZSH_THEME"; whence -w p10k'
if [ "$(uname -s)" = "Linux" ]; then
  loginctl show-user "$USER" -p Linger
fi
# 按启用情况检查守护服务：
# systemctl --user is-active mihomo.service
# magpie daemon status
```

#### 维度 3：账号授权

逐项核实本机所需的外部账号授权状态（未登录即记为 **`待人工操作`**，不伪装通过）：

```bash
git config --global --get user.name
git config --global --get user.email
# 若启用 SSH：git ls-remote git@github.com:<owner>/<repo>.git HEAD
# 若启用 gh：gh auth status
# 若启用 Magpie：magpie codex && magpie claude
```

#### 维度 4：真实请求（独立于网络可达探测）

> 第 5.2 节的 4 站点探针**仅证明网络层可达**；是否真正可用必须由以下真实请求单独验收：

```bash
# 1. 若启用 Docker：
# Linux: sudo docker compose version && sudo docker run --rm hello-world
# macOS: docker compose version && docker run --rm hello-world

# 2. 若启用 Magpie 本地网关：
# curl --noproxy '*' -fsS http://127.0.0.1:3425/

# 3. 双 CLI 最小真实对话冒烟（必须看到模型实际返回 OK）：
smoke_dir="$(mktemp -d)"
codex exec --skip-git-repo-check -C "$smoke_dir" '只回复 OK，不调用工具，也不修改文件。'
(cd "$smoke_dir" && claude -p '只回复 OK，不调用工具，也不修改文件。' --max-turns 1)
rm -rf "$smoke_dir"
```

若启用了 Magpie，同时在 Magpie 中核对两次请求命中的 provider 与模型 ID。

### 11.2 脱敏交接报告模板

报告中**严禁出现** API Key、Token、订阅 URL、备份口令、私钥或带密钥的 Magpie Web 登录链接（仅提示运行 `magpie daemon status` 本机查看）：

```text
## 新设备初始化交接报告
- 设备与策略：<OS / 架构>｜路线：<默认平台原生 / 启用 mise>｜备份目录：<~/.config/life-note/backups/...>
- 选定渠道：Node=<来源>｜Python=<来源>｜Codex=<来源>｜Claude=<来源>｜Zsh=<OMZ+P10k>

### 1. 命令来源与版本
- [通过 / 按选项跳过 / 待人工操作 / 失败] 核心工具版本与单来源核验（附版本号与入口路径，不含凭据）

### 2. Shell 与服务持久化
- [状态] 交互/非交互 Zsh PATH、Powerlevel10k、字体（显示终端侧）
- [状态] Linux linger + environment.d + tmux / macOS Keychain + launchd + 代理状态

### 3. 账号授权
- [状态] Git 身份与 SSH 公钥连通
- [状态] gh auth status
- [状态] Codex / Claude / Magpie 凭据与默认模型绑定（仅记录模型 ID，不记录密钥）

### 4. 真实请求
- [状态] 网络可达探针（仅网络层：X/4）
- [状态] Docker hello-world（如启用）
- [状态] Magpie 网关健康检查（如启用）
- [状态] codex exec 真实回复 / claude -p 真实回复

### 待人工操作清单
- <逐条列出需要机主后续完成的交互项及对应续跑/复检命令>
```

### 11.3 日常升级与回退

按本机选定路线执行对应升级命令（切勿跨渠道重复安装）：

```bash
# 1. 平台包管理器升级
# macOS: brew update && brew upgrade && brew upgrade --cask codex   # 若 claude-code 也走 cask 则一并升级
# Ubuntu/Debian: sudo apt-get update && sudo apt-get upgrade -y
# Fedora: sudo dnf upgrade -y

# 2. 官方独立安装器升级（仅对本机通过该渠道安装的工具执行）
# claude doctor && claude update                                      # 原生 Claude Code（默认自动更新）
# curl -fsSL https://chatgpt.com/codex/install.sh | sh                # Linux/独立版 Codex
# uv self update && pnpm self-update                                  # Linux 独立版 uv / pnpm
# git -C "$HOME/.fzf" pull --ff-only && "$HOME/.fzf/install" --bin    # Linux 官方版 fzf
# magpie update                                                       # 若启用 Magpie

# 3. 若启用了 mise（仅升级 mise 托管的工具）
# mise self-update && mise up

# 4. Zsh 生态升级（见 Zsh.md 第 12 节）
omz update
```

撤销 Magpie 绑定：`magpie codex default && magpie claude default`。如需从第 5.3 节备份恢复，仅按字段还原对应文件，不删除 Docker volume、SSH 密钥或项目目录。

安装命令与上游渠道于 2026-12-03 核对；新设备执行时以各软件当前官方文档与实际帮助为准。
