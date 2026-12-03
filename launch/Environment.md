# 新设备持久化配置（架构与执行手册）

> **还没把新机连上 Persona 或还没跑起引导 Agent？** 请先看 [新机冷启动（人工直接复制执行）](./Bootstrap.md)——里面包含 Persona 助手总控接管协议，以及纯净系统 3 分钟冷启动命令。Windows 原生环境见 [Windows 专区](./windows/index.md)。

本手册同时面向**审阅与决策的机主本人**和**执行初始化的 Agent / 自动化脚本**。在开跑前，先明确三件事：

1. **这台机器装什么**：macOS 工作站优先走 **Homebrew + 上游官方安装渠道**，Linux 服务器走**系统包管理器 + 上游官方安装渠道**；运行时基线固定为 **Node 24 LTS**、**Python 3.12**，**Go 按需启用**。
2. **每个工具以后由谁更新**：每台机器上**每种工具只保留一个安装来源**，由该渠道唯一负责升级，杜绝多来源混装。
3. **哪些步骤需要本人操作**：遇到 `sudo` 密码、macOS 系统弹窗（Xcode CLT / Docker Desktop）、浏览器 OAuth 登录、SSH 密钥口令或 API Key / 订阅输入时暂停并交由人工处理，其余步骤可幂等推进与续跑。

> **关于多版本管理（`mise`）**：默认无需安装 `mise`。仅当你需要按项目目录切换多个 Node / Python / Go 版本、锁定精确版本或跨多机复现同一清单时，再参考文末 [附录 A：可选多版本管理方案（mise）](#附录-a-可选多版本管理方案-mise)。

---

## 1. 默认安装策略、复用与迁移原则

### 1.1 平台默认安装路线

- **macOS 工作站**：
  - 使用 **Homebrew**（配套声明式清单 `launch/config/Brewfile`）管理底座工具（含 `git-lfs`）、`node@24`、`python@3.12`、`pnpm`、`uv`、通用 CLI（`fzf`、`zoxide`、`ripgrep`、`jq`、`gh`）、`MesloLGS NF` 字体、桌面客户端必备工具（**iTerm2**、**VS Code** 及默认文本编辑器配置工具 `duti`、开源 Xcode 版本管理器 **Xcodes** CLI + `aria2` + `xcodes-app`）、`codex` cask 以及按需 GUI（Docker Desktop、Clash Verge Rev、Go）。
  - **Claude Code** 与 **Magpie** 使用各自官方原生安装器（若希望把 Claude Code 也统一交由 `brew upgrade` 控版本，可在单机上二选一改用 `brew install --cask claude-code`）。
- **Linux 服务器**：
  - 使用发行版包管理器（`apt-get` / `dnf`）安装系统底座（含 `git-lfs` 并执行 `git lfs install`）、`ripgrep`、`jq` 与编译链；GitHub CLI（`gh`）与 Docker Engine 走各自官方系统仓库；Node 24 LTS 走 NodeSource 官方源。
  - `pnpm`、`uv`、`fzf`、`zoxide`、`codex`、`claude` 与按需 `magpie --tui` 使用各自上游官方安装器；Python 3.12 复用 Ubuntu 24.04 系统自带版本或其他发行版通过 `uv python install 3.12` 补齐；Go 按需走官方 tarball。
- **Windows 客户端**：
  - 参见 [Windows 基础环境](./windows/Basic/Windows.md)，通过 `winget` 安装 **VS Code**（并设为默认文本编辑器）、**Git 与 Git LFS**（并执行 `git lfs install`）以及 JDK、Make 等桌面开发依赖。

### 1.2 已有安装如何复用，何时需要迁移？

动手前先做只读盘点，遵循**“先复用、不盲拆；有冲突再迁移”**：

- **优先复用**：若机器上已有健康且满足版本基线的安装（如既有的 Homebrew 运行时、`nvm` / `fnm` / `pyenv` / `conda`、官方原生 `claude` 或 `codex`），**默认直接复用现状**，在交接报告中如实登记其实际来源与升级命令，不强制卸载重装。
- **满足以下任一条件时再执行迁移**：
  1. **低于版本基线**：如 Node `< 22`、`fzf < 0.48`（不支持 `fzf --zsh`）、缺少 Python 3.12。
  2. **多来源冲突**：`which -a <tool>` 出现多份不同来源的同名命令（例如冷启动遗留的 `~/.local/bootstrap-node`、`npm -g` 与原生二进制并存）。
  3. **旧渠道失效或不便维护**：如手工散装的过期二进制或已停止维护的脚本。
  4. **新增项目级多版本诉求**：从单版本基线升级为多版本切换时，再按文末 [附录 A](#附录-a-可选多版本管理方案-mise) 迁入 `mise`。
- **标准迁移顺序（先立后破）**：仓库外备份 → 安装目标唯一来源 → 新终端核验 `which -a` 首个命中与版本号 → 卸载旧来源或删掉旧目录（**保留** `~/.claude`、`~/.codex`、`~/.ssh`、`~/.gitconfig` 等用户配置与凭据目录）。

---

## 2. 完整工具清单与更新责任

每台机器对同一工具**只选择一个安装来源**；可选组件在执行前明确开关。

|类别|工具 / 组件|macOS 默认来源|Linux 默认来源|是否可选|由谁更新|如何验收|
|:---|:---|:---|:---|:---|:---|:---|
|**底座工具**|`git`、`zsh`、`tmux`、`curl`、`wget`、`tree`、`htop`、`rsync`、编译链|Xcode CLT + `brew install`（`zsh` 用系统自带）|`apt-get` / `dnf`（含 `build-essential` 或 `gcc`）|必装|OS 更新 / `brew upgrade` / `apt`/`dnf`|`git --version && tmux -V && zsh --version`|
|**底座工具**|Git LFS（`git-lfs`）|`brew install git-lfs && git lfs install`|`apt-get` / `dnf install git-lfs && git lfs install`（Windows 见 [Windows 基础环境](./windows/Basic/Windows.md)）|必装（全链路）|Homebrew / `apt`/`dnf` / `winget`|`git lfs version && git config --global --get filter.lfs.process`|
|**运行时**|Node.js 24 LTS|`brew install node@24`（keg-only）|NodeSource `setup_24.x` + `apt`/`dnf`（无代理用 `npmmirror`）|必装|Homebrew / NodeSource|`node -v`（主版本 `v24`）|
|**运行时**|`pnpm`|`brew install pnpm`（独立二进制，不拉取多余 `node`）|`curl -fsSL https://get.pnpm.io/install.sh \| sh -`|必装|Homebrew / `pnpm self-update`|`pnpm -v`|
|**运行时**|Python 3.12|`brew install python@3.12`|Ubuntu 24.04 自带 3.12；其他发行版用 `uv python install 3.12`|必装|Homebrew / OS / `uv`|`python3 --version`（`3.12.x`）|
|**运行时**|`uv`|`brew install uv`|`curl -LsSf https://astral.sh/uv/install.sh \| sh`|必装|Homebrew / `uv self update`|`uv --version`|
|**运行时**|Go 工具链|`brew install go`|官方 tarball（`go.dev/dl` → `/usr/local/go`）|**可选（按需）**|Homebrew / 官方 tarball|`go version`|
|**通用 CLI**|`fzf`（需 `>= 0.48`）|`brew install fzf`|官方 Git 仓库 `~/.fzf/install --bin`（避开 Ubuntu 旧版 apt）|必装|Homebrew / `~/.fzf` `git pull`|`fzf --version`（`>= 0.48`）|
|**通用 CLI**|`zoxide`|`brew install zoxide`|`curl -sSfL https://raw.githubusercontent.com/ajeetdsouza/zoxide/main/install.sh \| sh`|必装|Homebrew / 重跑安装脚本|`zoxide --version`|
|**通用 CLI**|`ripgrep`（`rg`）、`jq`|`brew install ripgrep jq`|`apt-get` / `dnf install ripgrep jq`|必装|Homebrew / `apt`/`dnf`|`rg --version && jq --version`|
|**通用 CLI**|GitHub CLI（`gh`）|`brew install gh`|GitHub 官方 `apt` / `dnf` 源|推荐（授权**可选**）|Homebrew / `apt`/`dnf`|`gh --version`；授权看 `gh auth status`|
|**Zsh 生态**|Oh My Zsh + Powerlevel10k + 3 插件|官方 `install.sh` + Git 克隆至 `~/.oh-my-zsh/custom/`|同左（与运行时安装渠道完全解耦）|必装|`omz update` + 自定义目录 `git pull`|`zsh -n ~/.zshrc` + `whence -w p10k`|
|**字体**|`MesloLGS NF`（Nerd Font）|`brew install --cask font-meslo-lg-nerd-font`|Linux 桌面下载至 `~/.local/share/fonts` + `fc-cache`|仅显示终端侧必装|Homebrew / 手动更新字体|终端图标与 Powerlevel10k 提示符无乱码|
|**桌面终端**|iTerm2|`brew install --cask iterm2` + 导入 `launch/config/iterm2-profile.json` 设为默认 Profile|不适用（仅 macOS）|macOS 必装|应用内自更新 / `brew upgrade --cask iterm2`|`test -d "/Applications/iTerm.app"` + `Default Bookmark Guid` 生效 + 无方框乱码|
|**桌面编辑器**|Visual Studio Code（默认文本编辑器）|`brew install --cask visual-studio-code` + `brew install duti`（设 UTI 与 `core.editor`）|Linux 无界面服务器跳过；Windows 见 [Windows 基础环境](./windows/Basic/Windows.md)（`winget`）|客户端必装（macOS / Windows）|应用内自更新 / `brew upgrade --cask` / `winget`|`code --version` + `git config --global --get core.editor` + `duti -x txt`|
|**Apple / Xcode**|Xcodes（开源 Xcode 版本管理器）|`brew install xcodes aria2`（CLI）+ `brew install --cask xcodes-app`（GUI）|不适用（仅 macOS）|macOS 必装|Homebrew（`xcodes`）+ Xcodes.app 自更新 / `brew upgrade --cask xcodes-app`|`xcodes version` + `xcodes installed`|
|**AI CLI**|Codex CLI|默认 `brew install --cask codex`（备选官方独立脚本）|默认 `curl -fsSL https://chatgpt.com/codex/install.sh \| sh`（无代理兜底 `npm -g`）|必装（单来源）|见第 2.1 节对照表|`which -a codex` 唯一 + `codex --version` + 真实请求|
|**AI CLI**|Claude Code|默认 `curl -fsSL https://claude.ai/install.sh \| bash`（备选 `brew install --cask claude-code`）|默认 `curl -fsSL https://claude.ai/install.sh \| bash`（无代理兜底 `npm -g`）|必装（单来源）|见第 2.1 节对照表|`which -a claude` 唯一 + `claude doctor` + 真实请求|
|**容器**|Docker + Compose|`brew install --cask docker-desktop`|Docker 官方 `apt` / `dnf` 源（Docker Engine）|**可选**|Docker Desktop 自更新 / `apt`/`dnf`|`docker compose version` + `docker run --rm hello-world`|
|**模型网关**|Magpie|`curl -fsSL https://usemagpie.ai/install.sh \| sh`|无图形服务器加 `-s -- --tui`|**可选**|`magpie update`|`magpie daemon status` + `127.0.0.1:3425` + 真实请求|
|**代理**|Clash Verge Rev / Mihomo|`brew install --cask clash-verge-rev`|官方发布二进制至 `~/.local/bin/mihomo` + `systemd --user`|**可选**（直连 `4/4` 跳过）|客户端自更新 / 替换官方二进制|[Proxy.md 第 4 节](./Proxy.md#_4-验收与交接)|

### 2.1 Codex 与 Claude Code：命令入口、实际二进制与版本管理者

排查“版本不生效”或“升级完还是旧版”时，必须分清三层结构：**命令入口**（`PATH` 找到的软链或包装脚本）、**实际二进制**（磁盘上真正执行的程序）与**版本管理者**（谁负责替换和升级它）。

|工具与选定渠道|命令入口（`command -v`）|实际二进制位置|版本管理者与升级命令|单机约束|
|:---|:---|:---|:---|:---|
|**Codex · macOS Homebrew Cask**（macOS 默认）|`$HOMEBREW_PREFIX/bin/codex`（软链）|`$HOMEBREW_PREFIX/Caskroom/codex/<ver>/bin/codex`|**Homebrew**（无后台自更新）：`brew upgrade --cask codex`|同时生成 `zsh` 补全；切此渠道前删旧 npm / 独立版|
|**Codex · 官方独立安装器**（Linux 默认 / Mac 备选）|`~/.local/bin/codex`（软链）|`~/.codex/packages/standalone/current/bin/codex`（指向 `releases/<ver>`）|**Codex 独立安装器**（支持内置自更新或重跑 `https://chatgpt.com/codex/install.sh`）|不依赖 Node；切此渠道前移除 Homebrew / npm 副本|
|**Codex · npm 全局包**（无代理镜像兜底）|`<npm prefix>/bin/codex`（Node 包装入口）|`node_modules/@openai/codex` 内对应平台原生二进制|**npm**：`npm install -g @openai/codex@latest`|需与正式 Node 24 绑定；外网恢复后可切回官方独立版或 Homebrew|
|**Claude Code · 官方原生安装器**（macOS & Linux 默认）|`~/.local/bin/claude`（软链）|`~/.local/share/claude/versions/<ver>`|**Claude Code 内置自更新**（后台自动更新，手工用 `claude update`）|官方首选、无需 Node；严禁加 `sudo` 运行 `install.sh`|
|**Claude Code · macOS Homebrew Cask**（Mac 备选）|`$HOMEBREW_PREFIX/bin/claude`（软链）|`$HOMEBREW_PREFIX/Caskroom/claude-code/<ver>/claude`|**Homebrew**（不后台自更新）：`brew upgrade --cask claude-code`|适合希望统一由 `brew upgrade` 控版本的 Mac 工作站|
|**Claude Code · npm 全局包**（仅无代理冷启动兜底）|`<bootstrap-node 或 npm prefix>/bin/claude`|依赖 Node 22+ 运行|**npm**：`npm install -g @anthropic-ai/claude-code@latest`|外网恢复后建议切回官方原生版并删掉 `~/.local/bootstrap-node`|

> 核验三层归属：`which -a codex claude` 检查是否只有唯一入口；`ls -la "$(command -v codex)" "$(command -v claude)"`（Linux 可用 `readlink -f`）确认实际二进制指向。若按附录 A 启用了 `mise` 托管 `codex`，其入口位于 `~/.local/share/mise/shims/codex`、二进制位于 `~/.local/share/mise/installs/codex/<ver>/`，同样须与上表其他渠道互斥。

---

## 3. 执行路线图与人工介入点

|阶段|动作|是否可选|需人工操作？|
|:---|:---|:---|:---|
|**1. 盘点与备份**|只读检查系统、已有工具冲突、外网 `4/4` 连通性；备份旧配置到仓库外|必选|确认缺失参数与可选开关|
|**2. OS 底座与平台包管理器**|安装编译链、`git`、`git-lfs`（并执行 `git lfs install`）、`zsh`、`tmux` 等；macOS 装 Xcode CLT + Homebrew|必选|Linux 需 `sudo`；macOS 需点选 Xcode 弹窗|
|**3. 外网分流与按需代理**|`4/4` 直连可达则跳过；不可达时配已有代理或部署 Clash / Mihomo|**可选**|仅在直连不通且需导入订阅时提供订阅 URL|
|**4. Git、SSH 与全局忽略**|配置姓名/邮箱、`.gitignore_global`、`ed25519` 密钥与保活|**可选**|设置 SSH 密钥口令并在 Git 平台登记公钥|
|**5. 运行时、通用 CLI 与客户端套件**|macOS 走 Homebrew（含 iTerm2、VS Code 默认编辑器与 Xcodes）；Linux 走系统源与上游官方脚本（Go 按需）|必选（Go **可选**）|Linux 装 NodeSource/`gh` 需 `sudo`；Xcodes 下载 Xcode 需 Apple ID 登录|
|**6. Zsh 生态与 PATH**|按 [Zsh.md](./Zsh.md) 装 Oh My Zsh + P10k + 插件 + 字体，写交互与非交互 PATH|必选|字体需在显示终端侧安装与启用|
|**7. AI CLI 收口与 `gh` 授权**|确保 `codex` 与 `claude` 来源唯一，清理 `~/.local/bootstrap-node`，按需授权 `gh`|`gh` 授权**可选**|`gh auth login` 需浏览器确认|
|**8. Docker 容器环境**|Linux 装 Docker Engine；macOS 装 Docker Desktop|**可选**|Linux 需 `sudo`；macOS 首次启动需系统弹窗确认|
|**9. 持久化运行底座**|Linux `linger` + `environment.d` + `tmux`；macOS Keychain + `launchd`|必选|Linux `enable-linger` 需 `sudo`；Mac Keychain 可能输口令|
|**10. Magpie 模型网关**|安装 daemon、接入 provider、绑定默认模型并清理冷启动变量|**可选**|输入 API Key / 订阅登录 / 备份口令|
|**11. 四维验收与脱敏交接**|分 4 维度逐项标状态，输出无凭据交接报告|必选|处理标为「待人工操作」的交互项|

---

## 4. 本地观测与官方渠道编排工具（`envctl.py`）

仓库已自带零依赖的轻量 Python 3 工具 `launch/tools/envctl.py`（配套清单 `launch/config/tools.json`），**不做多版本切换或后台守护进程**，专注解决三件高 ROI 实事：

1. **统一本地观测与看板**：检查每个工具是否安装、命令入口（`command -v`）、实际二进制（`readlink -f`）、渠道归属、版本号、`which -a` 多来源冲突与基础持久化状态；支持终端表、脱敏 JSON（可直接接入 Persona 多机看板）与临时本地只读 Web 看板（仅监听 `127.0.0.1`，不常驻）。
2. **官方渠道安装**：按平台（macOS Homebrew / Linux 官方源与独立脚本）预览并调用官方安装命令，默认复用已有健康安装。
3. **按实际渠道升级**：根据探测到的每个工具实际安装渠道执行对应官方升级命令；发现多来源冲突或 `~/.local/bootstrap-node` 残留时自动阻断，防止跨渠道混装。

常用命令（均可在任意目录运行，只读命令不修改系统）：

```bash
# 1. 终端观测表（可加 --net 附带 4 站点网络层探测，加 --json 输出脱敏 JSON 供 Persona 看板消费）
python3 launch/tools/envctl.py status
python3 launch/tools/envctl.py status --json

# 2. 启动临时本地只读 Web 看板（仅监听 127.0.0.1:8765，按 Ctrl+C 退出）
python3 launch/tools/envctl.py dashboard

# 3. 预览官方渠道安装计划 / 执行安装（默认仅处理缺失的必装项，--all 含可选项）
python3 launch/tools/envctl.py plan
python3 launch/tools/envctl.py install --dry-run --only codex,claude

# 4. 按实际探测渠道预览或执行官方升级
python3 launch/tools/envctl.py upgrade --dry-run
```

### 4.1 后续完整自动化脚本的扩展契约

若进一步把全流程（含仓库外备份、幂等配置合并与人工断点续跑）封装进自动化脚本，需额外遵守：

- **独立可选功能开关**：`--with-git-ssh`、`--with-gh-auth`、`--with-docker`、`--with-go`、`--with-magpie`、`--with-proxy`（默认按 4 站点探针判定）、`--with-mise`（默认关闭）。
- **仓库外安全备份与幂等合并**：修改配置前备份至 `~/.config/life-note/backups/<YYYYMMDD-HHMMSS>/`（目录 `700`，敏感文件 `600`），所有配置片段以 `# >>> life-note ... >>>` 成对边界标记做幂等更新。
- **人工断点暂停与续跑**：在 `~/.config/life-note/state.json`（权限 `600`，严禁存凭据）记录步骤状态（`done` / `waiting_human` / `skipped` / `failed`）；遇 `sudo` 密码、macOS 弹窗、浏览器 OAuth 登录、SSH 口令或凭据输入时暂停并提示人工操作，完成后支持 `--resume` 从该步续跑。
- **四维验收与脱敏交接**：按第 11 节输出无凭据报告。

---

## 5. 环境探测、参数确认与配置备份

> **本节目标**：摸清机器现状、决定是否需要代理与是否复用已有工具，并在仓库外完成安全备份。 ｜ **人工配合**：确认缺失参数与可选开关。

### 5.1 待确认参数表

|参数|用途|默认策略|
|:---|:---|:---|
|`DEVICE_ROLE`（macOS 工作站 / Linux 服务器）|决定桌面工具 vs 服务端持久化项|按系统自动推断，可显式覆盖|
|`NETWORK_MODE`（`direct` / `existing_proxy` / `subscription` / `mirror`）|决定是否跳过代理与是否启用国内镜像|由下方 `4/4` 探针自动判定，全通默认 `direct`|
|`GIT_USER_NAME`、`GIT_USER_EMAIL`|Git 提交身份（若启用 Git/SSH）|优先复用已有值，缺失问用户|
|`CODEX_CHANNEL` / `CLAUDE_CHANNEL`|单机唯一 AI CLI 渠道|macOS 默认 `brew-cask` / `native`；Linux 默认 `native` / `native`|
|可选开关（Git/SSH、`gh` 登录、Docker、Go、Magpie、代理）|按机器定位裁剪组件|每项独立可选，未启用标记为「按选项跳过」|

### 5.2 只读盘点与网络可达性探测

先采集系统、已有工具多路径冲突与 4 站点网络可达性（注意：**此探测仅说明网络层可达，不代表模型授权或真实请求成功**）：

```bash
uname -s
uname -m
id -un
printf 'SHELL=%s\n' "$SHELL"
[ -f /etc/os-release ] && cat /etc/os-release
printf 'PROXY_ENV=%s\n' "${HTTPS_PROXY:-${https_proxy:-none}}"
[ -d "$HOME/.local/bootstrap-node" ] && printf 'BOOTSTRAP_NODE=present\n' || printf 'BOOTSTRAP_NODE=absent\n'
for tool in brew zsh git git-lfs ssh curl wget tmux tree htop rsync node pnpm python3 uv fzf zoxide rg jq gh go docker code duti xcodes codex claude magpie nvm mise; do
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
git lfs install
```

#### Ubuntu / Debian

```bash
sudo apt-get update
sudo apt-get install -y \
  ca-certificates curl wget git git-lfs openssh-client zsh \
  tmux tree htop rsync vim ripgrep jq python3 python3-venv \
  build-essential pkg-config gzip unzip gnupg
git lfs install
```

#### Fedora

```bash
sudo dnf install -y \
  ca-certificates curl wget git git-lfs openssh-clients zsh \
  tmux tree htop rsync vim ripgrep jq python3 \
  gcc gcc-c++ make pkgconf-pkg-config gzip unzip
git lfs install
```

其他 Linux 发行版按 `/etc/os-release` 选用自身包管理器，不混用 Ubuntu 仓库源；所有平台装完 `git-lfs` 后都必须立即执行一次 `git lfs install`（幂等操作，即使跳过第 6.3 节 Git 身份配置也会注册全局 `filter.lfs` 钩子）。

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

> **本节目标**：按平台原生渠道装齐 Node 24 LTS、Python 3.12、`pnpm`、`uv`、通用 CLI 与 Zsh 生态。 ｜ **人工配合**：Linux 添加官方仓库需 `sudo`；字体安装在显示终端侧。

### 7.1 macOS（Homebrew + `launch/config/Brewfile`）

直接通过 Homebrew 安装运行时、通用 CLI、桌面编辑器、Xcodes 与 Nerd Font（推荐直接执行 `brew bundle --file=launch/config/Brewfile` 一次拉齐）：

```bash
brew install node@24 python@3.12 pnpm uv fzf zoxide ripgrep jq gh
brew install --cask font-meslo-lg-nerd-font
# 按需启用 Go：
# brew install go
```

> **重要 PATH 说明（上游实测）**：Homebrew 的 `node@24` 是 **keg-only**（不会自动链接到 `$HOMEBREW_PREFIX/bin`），必须将 `$HOMEBREW_PREFIX/opt/node@24/bin` 加入 `PATH`；同时将 `$HOMEBREW_PREFIX/opt/python@3.12/libexec/bin` 置于 `$HOMEBREW_PREFIX/bin` 之前，确保默认 `python3` 固定为 `3.12`；`pnpm` 为独立二进制，不会拉取多余版本的 `node`。这些路径均已在 [Zsh.md 第 8 节](./Zsh.md#_8-写入-zshenv-与-zshrc) 的默认模板中配齐。

临时在当前终端加载上述路径并核对：

```bash
brew_prefix="$(brew --prefix)"
export PATH="$brew_prefix/opt/node@24/bin:$brew_prefix/opt/python@3.12/libexec/bin:$brew_prefix/bin:$PATH"
node -v && pnpm -v && python3 --version && uv --version
fzf --version && zoxide --version && rg --version | head -n 1 && jq --version && gh --version | head -n 1
```

#### macOS 客户端补充：iTerm2、VS Code（设为默认文本编辑器）与 Xcodes

1. **安装 iTerm2 并预配 Nerd Font + 深色主题（防止首开白底与方框乱码）**：

iTerm2 首次安装默认使用 `Monaco` 字体（缺少 Powerlevel10k 图标，会导致方框问号与提示符断行错位）以及浅色白底。通过仓库配套的 Dynamic Profile（`launch/config/iterm2-profile.json`，内含 `MesloLGSNerdFontMono-Regular` 字体、矢量 Powerline 字形与「海上生明月」深色配色）自动对齐并设为默认 Profile：

```bash
brew install --cask iterm2

# 导入声明式 Dynamic Profile 并设为新建窗口默认 Profile + 暗色 Minimal 标题栏
mkdir -p "$HOME/Library/Application Support/iTerm2/DynamicProfiles"
cp launch/config/iterm2-profile.json "$HOME/Library/Application Support/iTerm2/DynamicProfiles/life-note.json"
defaults write com.googlecode.iterm2 "Default Bookmark Guid" -string "5F3A7B10-8C4E-4A92-B6E1-202612030001"
defaults write com.googlecode.iterm2 TabStyleWithAutomaticOption -int 5

test -d "/Applications/iTerm.app" && echo "iTerm2 已安装"
defaults read com.googlecode.iterm2 "Default Bookmark Guid"
```

> **重要提示**：如果执行上述命令时 iTerm2 **已经处于运行状态**，请先按 **`⌘Q` 完全退出** iTerm2 再重新打开，才会加载新的默认 Profile 与深色外观（已打开的旧窗口不会自动切换字体与配色）。如需调整字号（如改为 `12 pt`）或切换其他深色预设（如 `Clear Dark`），可在 **Settings（`⌘,`）› Profiles › Text / Colors** 随时微调；详情见 [Zsh.md 第 10 节](./Zsh.md#_10-安装-nerd-font-与终端外观-显示终端侧)。

2. **安装 Visual Studio Code 与 `duti`，并设为默认文本编辑器**（Homebrew Cask 会自动将 `code` 命令软链到 `$HOMEBREW_PREFIX/bin/code`）：

```bash
brew install --cask visual-studio-code
brew install duti

# 1. 将 VS Code 设为 Git 默认文本编辑器（本地交互 Shell 的 EDITOR/VISUAL 由 Zsh.md 同步配置）
git config --global core.editor "code --wait"

# 2. 通过 duti 将 macOS 常见纯文本与代码类型设为 VS Code 默认打开
for uti in \
  public.plain-text public.source-code public.shell-script \
  public.json public.yaml public.xml net.daringfireball.markdown
do
  duti -s com.microsoft.VSCode "$uti" all
done
for ext in .txt .md .json .yaml .yml .toml .ini .conf .log .sh .zsh .py .ts .tsx .js .go .rs; do
  duti -s com.microsoft.VSCode "$ext" all
done

# 核验生效结果（应输出 Visual Studio Code / com.microsoft.VSCode）
code --version | head -n 1
git config --global --get core.editor
duti -x txt
```

> 若个别文件后缀此前被其他 App 锁定，可在 Finder 中右键该文件 → **显示简介（`⌘I`）** → **打开方式**选择 **Visual Studio Code** → 点击**全部更改**。

3. **安装 Xcodes（开源 Xcode 版本管理器）**：

安装 CLI（`xcodes` + 推荐加速器 `aria2`）与图形界面客户端（`xcodes-app`，注意 Homebrew Cask 名称是 `xcodes-app` 而非 `xcodes`；二者安装路径独立，互不冲突）：

```bash
brew install xcodes aria2
brew install --cask xcodes-app

xcodes version
xcodes installed || true
```

> 使用 `xcodes install <版本>` 或打开 `/Applications/Xcodes.app` 下载 Xcode 时，需要人工登录 Apple ID 并通过双重认证，初始化阶段仅装好管理器本身即可；若需立即安装特定版本 Xcode，在交接报告中标为 `待人工操作` 交由机主完成登录。

### 7.2 Linux（系统仓库与上游官方渠道）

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

> 纯无代理且无法访问 NodeSource 时，可从 `https://npmmirror.com/mirrors/node/latest-v24.x/` 下载正式 tarball 解压至 `$HOME/.local/node-24` 并加入 PATH。

2. **`pnpm` 与 `uv`（上游官方独立安装器）**，并对齐 Python 3.12 基线：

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

5. **Go 工具链（可选，按需启用）**：从 [go.dev/dl](https://go.dev/dl/) 下载对应架构的 Linux 官方 tarball 解压至 `/usr/local/go`（`sudo rm -rf /usr/local/go && sudo tar -C /usr/local -xzf go*.linux-*.tar.gz`），将 `/usr/local/go/bin` 与 `$HOME/go/bin` 加入 PATH；国内网络按需执行 `go env -w GOPROXY=https://goproxy.cn,direct`。

### 7.3 配置 Zsh 生态与交互/非交互 PATH

执行 [Zsh 环境配置](./Zsh.md) 完成 Oh My Zsh、Powerlevel10k（仓库配套「海上生明月」`.p10k.zsh`）、3 个插件、Nerd Font 与默认 PATH 写入。Zsh 主题、字体与插件配置**与运行时渠道完全解耦**。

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

- **仅无代理直连受限时兜底（npm 全局包）**：在正式 Node 24 环境下执行 `npm install -g --registry=https://registry.npmmirror.com @openai/codex@latest`。

### 8.2 安装 Claude Code（单机只选一种渠道）

- **macOS 与 Linux 默认（官方原生安装器，支持后台自动更新；严禁加 `sudo`）**：

```bash
curl -fsSL https://claude.ai/install.sh | bash
```

- **macOS 备选（Homebrew Cask，偏好统一由 `brew upgrade` 控版本时）**：

```bash
brew install --cask claude-code
```

- **仅纯无代理网络过渡**：在正式 Node 24 环境下用 `npmmirror` 安装 `@anthropic-ai/claude-code@latest`，待外网可用后切回官方原生版并卸载 npm 全局包。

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
zsh -lic 'for t in zsh git git-lfs tmux node pnpm python3 uv fzf zoxide rg jq gh go docker codex claude magpie; do printf "%-8s " "$t"; command -v "$t" || printf "missing\n"; done'
zsh -lic 'git lfs version; git config --global --get filter.lfs.process; node -v; pnpm -v; python3 --version; uv --version; fzf --version; zoxide --version; rg --version | head -n 1; jq --version; gh --version | head -n 1; codex --version; claude --version'
# macOS 客户端额外核验 iTerm2（含默认 Profile）、VS Code 默认编辑器与 Xcodes：
if [ "$(uname -s)" = "Darwin" ]; then
  zsh -lic 'test -d "/Applications/iTerm.app" && test -f "$HOME/Library/Application Support/iTerm2/DynamicProfiles/life-note.json" && defaults read com.googlecode.iterm2 "Default Bookmark Guid"; code --version | head -n 1; git config --global --get core.editor; duti -x txt; xcodes version'
fi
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
# macOS 若需立即通过 Xcodes 下载 Xcode：由机主交互登录 Apple ID（否则标记为待人工操作）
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
- 设备与策略：<OS / 架构>｜路线：<默认平台原生 / 附录 A mise>｜备份目录：<~/.config/life-note/backups/...>
- 选定渠道：Node=<来源>｜Python=<来源>｜Codex=<来源>｜Claude=<来源>｜Zsh=<OMZ+P10k>

### 1. 命令来源与版本
- [通过 / 按选项跳过 / 待人工操作 / 失败] 核心工具版本、Git LFS 钩子（`filter.lfs.process`）与单来源核验（附版本号与入口路径，不含凭据）
- [状态] 客户端项（macOS / Windows）：VS Code 默认文本编辑器（`core.editor` + 系统文件关联），macOS 另核验 iTerm2（已导入深色 Dynamic Profile 并设 `MesloLGSNerdFontMono-Regular`，若正在运行已提示 `⌘Q` 重启）与 Xcodes（CLI / App）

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

按本机选定渠道执行对应升级命令（切勿跨渠道重复安装）：

```bash
# 1. 平台包管理器升级
# macOS: brew update && brew upgrade && brew upgrade --cask codex xcodes-app   # iTerm2 与 VS Code 支持应用内自更新，也可一并 brew upgrade --cask；若 claude-code 也走 cask 则一并升级
# Ubuntu/Debian: sudo apt-get update && sudo apt-get upgrade -y
# Fedora: sudo dnf upgrade -y

# 2. 官方独立安装器升级（仅对本机通过该渠道安装的工具执行）
# claude doctor && claude update                                      # 原生 Claude Code（默认自动更新）
# curl -fsSL https://chatgpt.com/codex/install.sh | sh                # Linux/独立版 Codex
# uv self update && pnpm self-update                                  # Linux 独立版 uv / pnpm
# git -C "$HOME/.fzf" pull --ff-only && "$HOME/.fzf/install" --bin    # Linux 官方版 fzf
# magpie update                                                       # 若启用 Magpie

# 3. Zsh 生态升级（见 Zsh.md 第 12 节）
omz update
```

撤销 Magpie 绑定：`magpie codex default && magpie claude default`。如需从第 5.3 节备份恢复，仅按字段还原对应文件，不删除 Docker volume、SSH 密钥或项目目录。

---

## 附录 A：可选多版本管理方案（`mise`）

大多数机器采用主文默认渠道即可，**不需要安装 `mise`**。仅当满足以下任一场景时，再考虑启用本附录：

- 需要在不同仓库目录间自动切换多个 Node / Python / Go 版本（支持 `.mise.toml`、`.nvmrc`、`.python-version`）；
- 需要严格锁定团队或项目的精确工具版本号；
- 需要在 macOS 与多台 Linux 服务器之间用同一份声明式清单复现一致版本。

### 启用与单来源约束

1. **避免重复安装**：由 `launch/config/mise.toml` 接管的运行时（Node 24、Python 3.12、`pnpm`、`uv`、按需 Go）与跨平台 CLI（`fzf`、`zoxide`、`ripgrep`、`jq`、`gh`），**不要再用 Homebrew / NodeSource / 独立脚本重复安装**；AI CLI（Codex、Claude Code）建议继续保留主文第 8 节的官方渠道。
2. **安装与应用清单**：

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
# 无代理模式可先导出 MISE_NODE_MIRROR_URL / npm_config_registry / UV_DEFAULT_INDEX
mise install
mise ls
```

3. **Shell 集成与升级**：按 [Zsh.md 第 8.3 节](./Zsh.md#_8-3-进阶-仅在启用-mise-时调整-path) 补充 `~/.local/share/mise/shims` 到 `.zshenv` 并在 `.zshrc` 中激活；日常升级改用 `mise self-update && mise up`。

安装命令与上游渠道于 2026-12-03 核对；新设备执行时以各软件当前官方文档与实际帮助为准。
