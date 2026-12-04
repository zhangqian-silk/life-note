# 新设备持久化配置（三端统一操作手册）

> **还没把新机连上 Persona 或还没跑起引导 Agent？** 请先看 [新机冷启动（人工直接复制执行）](./Bootstrap.md)——里面包含 Persona 助手总控接管协议与 5 秒外网直连探测。
>
> **三端共用同一入口**：macOS、Linux（Ubuntu / Debian / Fedora）与 Windows 的官方安装与升级命令已统一收敛到声明式清单 `launch/config/tools.json` 与零依赖脚本 `launch/tools/envctl.py`。任何新设备均按本手册执行同一套 `status → plan → install → upgrade` 流程，脚本自动根据当前系统调度对应官方渠道。

开跑前先明确三件事：

1. **这台机器装什么**：优先采用**各平台包管理器 + 上游官方安装渠道**（macOS 用 Homebrew + `Brewfile`；Linux 用 `apt`/`dnf` + 官方源/独立安装器；Windows 用 `winget` + 官方安装器）。运行时基线固定为 **Node 24 LTS**、**Python 3.12**，**Go 按需启用**；全链路必装并初始化 **Git LFS** 与 **GitHub CLI（`gh`）**；桌面客户端（macOS / Windows）补齐 **VS Code（默认文本编辑器）** 与 **QQ / 微信 / Steam**，macOS 额外补齐 **iTerm2（附深色 Dynamic Profile）** 与 **Xcodes**。
2. **每个工具以后由谁更新**：遵循**单来源原则**——每台机器对同一工具只保留一个安装来源，日常统一运行 `envctl.py upgrade` 按实际探测渠道升级，杜绝多来源混装。
3. **哪些步骤需要本人操作**：遇到 `sudo` 密码、macOS 弹窗（Xcode CLT / Docker Desktop / `⌘Q` 重启 iTerm2）、Apple ID 登录（Xcodes 下载 Xcode）、浏览器 OAuth 登录（`gh`）、Windows 系统默认应用绑定、SSH 密钥口令或模型 API Key 输入时暂停交由人工处理，其余步骤可幂等推进。

> **关于多版本管理（`mise`）**：默认无需安装 `mise`。仅当需要按项目目录切换多个 Node / Python / Go 版本时，再参考文末 [附录 A：可选多版本管理方案（mise）](#附录-a-可选多版本管理方案-mise)。

---

## 1. 默认安装策略、复用与迁移原则

### 1.1 平台默认安装路线

- **macOS 工作站**：使用 **Homebrew**（配套 `launch/config/Brewfile` 与 `launch/tools/envctl.py`）管理底座与 `git-lfs`、`node@24`（keg-only）、`python@3.12`、`pnpm`、`uv`、通用 CLI、`MesloLGS` Nerd Font、**iTerm2**（自动导入 `launch/config/iterm2-profile.json` 防止首开白底与方框乱码）、**VS Code** + `duti`（默认文本编辑器）、**Xcodes**（CLI `xcodes` + `aria2` + GUI `xcodes-app`）、**QQ / 微信 / Steam**、`codex` cask 及按需 GUI；**Claude Code** 与 **Magpie** 走官方原生安装器。
- **Linux 服务器**：使用 `apt-get` / `dnf` 安装底座、`git-lfs`、`ripgrep`、`jq` 与编译链；Node 24 LTS、GitHub CLI（`gh`）与按需 Docker Engine 走官方系统仓库；`pnpm`、`uv`、`fzf`、`zoxide`、`codex`、`claude` 与按需 `magpie --tui` 走上游官方安装器；Python 3.12 复用 Ubuntu 24.04 自带版本或其他发行版用 `uv python install 3.12` 补齐。
- **Windows 客户端**：通过 `envctl.py` 自动调用 `winget` 与官方 PowerShell 安装器拉齐 Git / Git LFS、VS Code、QQ / 微信 / Steam、Node LTS、Python 3.12、`pnpm`、`uv`、通用 CLI 与 AI CLI；Windows 系统默认应用、JDK / Make / Neo4j 与 PotPlayer 图形步骤见 [Windows 专区](./windows/index.md)。

### 1.2 已有安装如何复用，何时需要迁移？

动手前先做只读盘点，遵循**“先复用、不盲拆；有冲突再迁移”**：

- **优先复用**：机器上已有健康且满足版本基线的安装（如既有 Homebrew、`nvm` / `fnm` / `pyenv` / `conda`、官方原生 `claude` / `codex`），`envctl.py install` 默认自动跳过并复用现状。
- **满足以下任一条件时再迁移**：
  1. **低于版本基线**：如 Node `< 22`、`fzf < 0.48`、缺少 Python 3.12。
  2. **多来源冲突**：`which -a <tool>` 出现多份不同来源的同名命令（如冷启动遗留 `~/.local/bootstrap-node`、`npm -g` 与原生二进制并存）。
  3. **旧渠道失效或新增多版本诉求**：手工散装过期二进制，或需要按项目切换多版本时再按 [附录 A](#附录-a-可选多版本管理方案-mise) 迁入 `mise`。
- **标准迁移顺序（先立后破）**：仓库外备份 → 安装目标唯一来源 → 新终端核验首个命中与版本号 → 卸载旧来源（**保留** `~/.claude`、`~/.codex`、`~/.ssh`、`~/.gitconfig` 等用户配置目录）。

---

## 2. 全平台工具清单与更新责任

每台机器对同一工具**只选择一个安装来源**；实际可执行命令以 `launch/config/tools.json` 为单一真相源。

|类别|工具 / 组件|macOS 默认来源|Linux 默认来源|Windows 默认来源|是否可选|由谁更新|如何验收|
|:---|:---|:---|:---|:---|:---|:---|:---|
|**底座工具**|`git`、`zsh`、`tmux`、编译链等|Xcode CLT + Homebrew（`zsh` 自带）|`apt-get` / `dnf`|`winget`（`Git.Git`，不含 Unix 项）|必装|OS / Homebrew / `apt`/`dnf` / `winget`|`git --version`|
|**底座工具**|Git LFS（`git-lfs`）|`brew install git-lfs` + `git lfs install`|`apt`/`dnf` + `git lfs install`|`GitHub.GitLFS` + `git lfs install`|必装（全链路）|同底座包管理器|`git lfs version` + `filter.lfs.process`|
|**运行时**|Node.js 24 LTS|`brew install node@24`（keg-only）|NodeSource `setup_24.x`|`OpenJS.NodeJS.LTS`|必装|Homebrew / NodeSource / `winget`|`node -v`（`v24`）|
|**运行时**|`pnpm` / `uv`|Homebrew（独立二进制）|官方 `install.sh`|`pnpm.pnpm` / `astral-sh.uv`|必装|Homebrew / `self-update` / `winget`|`pnpm -v && uv --version`|
|**运行时**|Python 3.12|`brew install python@3.12`|Ubuntu 24.04 自带或 `uv python install 3.12`|`Python.Python.3.12`|必装|Homebrew / OS / `uv` / `winget`|`python3 --version`（Win 用 `python`）|
|**运行时**|Go 工具链|`brew install go`|官方 tarball（`/usr/local/go`，手动）|`GoLang.Go`|**可选**|Homebrew / tarball / `winget`|`go version`|
|**通用 CLI**|`fzf`（`>= 0.48`）、`zoxide`|Homebrew|官方 `~/.fzf` 与 `zoxide` 脚本|`junegunn.fzf` / `ajeetdsouza.zoxide`|必装|Homebrew / 官方脚本 / `winget`|`fzf --version && zoxide --version`|
|**通用 CLI**|`ripgrep`（`rg`）、`jq`、`gh`|Homebrew|`apt`/`dnf` + GitHub 官方源|`BurntSushi.ripgrep.MSVC` / `jqlang.jq` / `GitHub.cli`|必装（`gh` 授权可选）|Homebrew / `apt`/`dnf` / `winget`|`rg --version && jq --version && gh --version`|
|**Google 生态 CLI**|`gcloud`（GCP）、`colab`（Colab）、`gwscli` / `rclone`（Google 云盘）|`gcloud-cli` Cask / `uv tool` / 官方 `install.sh` / `brew install rclone`|官方 SDK / `uv tool` / 官方 `install.sh` / `rclone` 脚本|`Google.CloudSDK` / `install.ps1` / `Rclone.Rclone`（`colab` 走 WSL 2）|**可选**|各自官方渠道 / `uv tool upgrade`|[第 4.7 节](#_4-7-google-生态-cli-gcp-colab-google-云盘-可选)|
|**Zsh 与字体**|Oh My Zsh + P10k + 3 插件 + Meslo Nerd Font|官方脚本 + `font-meslo-lg-nerd-font`|官方脚本 + 桌面侧 `~/.local/share/fonts`|仅显示终端装字体|Linux/Mac 必装|`omz update` + `git pull` + Homebrew|[Zsh.md 第 11 节](./Zsh.md#_11-验证)|
|**桌面终端**|iTerm2|`brew install --cask iterm2` + 导入 `iterm2-profile.json`|不适用|不适用|macOS 必装|应用内自更新 / `brew upgrade --cask`|`/Applications/iTerm.app` + `Default Bookmark Guid`|
|**桌面编辑器**|Visual Studio Code（默认文本编辑器）|`visual-studio-code` + `duti` + `core.editor`|无界面服务器跳过|`Microsoft.VisualStudioCode` + 系统默认应用|客户端必装|应用内自更新 / `brew` / `winget`|`code --version` + `core.editor` + `duti -x txt`|
|**Apple / Xcode**|Xcodes（开源 Xcode 版本管理器）|`brew install xcodes aria2` + `cask xcodes-app`|不适用|不适用|macOS 必装|Homebrew + Xcodes.app 自更新|`xcodes version && xcodes installed`|
|**桌面常用应用**|QQ、微信、Steam|Homebrew Cask（`qq` / `wechat` / `steam`）|无界面服务器跳过|`Tencent.QQ.NT` / `Tencent.WeChat.Universal` / `Valve.Steam`|客户端必装|应用内自更新 / `brew` / `winget`|`/Applications/*.app` 或桌面启动扫码登录|
|**AI CLI**|Codex CLI & Claude Code|Codex 走 Cask / Claude 走官方原生|双原生独立安装器|Codex `npm -g` / Claude `install.ps1`|必装（单来源）|详见 [AI-CLI.md 第 1 节](./AI-CLI.md#_1-三层归属模型-命令入口、实际二进制与版本管理者)|唯一入口 + 真实对话冒烟|
|**Persona 服务**|Persona（`hub` / `node` / `manager`，仅装服务）|官方 `install.sh`（`launchd` 服务，不装客户端 App）|官方 `install.sh`（`systemd` 服务）|GitHub Release PowerShell（仅作 `node` 计划任务）|**按角色确认**|官方 Release / Hub 推送|[Persona.md 第 5 节](./Persona.md#_5-验收、日常升级与凭据安全)|
|**容器 / 网关 / 代理**|Docker / Magpie / Clash·Mihomo|Docker Desktop / Magpie 原生 / Clash Verge|Docker Engine（手动）/ Magpie `--tui` / Mihomo|Docker Desktop|**可选**|各自官方渠道|按启用项在专项手册验收|

---

## 3. 跨平台统一执行流（`envctl.py`）

`launch/tools/envctl.py` 为零外部依赖的 Python 3 单文件工具（**不做多版本切换或后台守护进程**），在 macOS、Linux、Windows 上运行完全一致的命令，内部自动按当前系统分派官方安装器与 Shell（Unix 用 `bash -lc`，Windows 用 PowerShell 逐条执行，任意一步失败立即停止）。

### 3.1 第一步：只读盘点与本地看板

先跑一次带 4 站点网络层探针的只读盘点（注意：网络探针**仅证明网络层可达**，不代表模型授权成功）：

```bash
# 1. 终端状态表（查看每个工具状态、渠道、版本、入口与实际二进制、冲突与持久化检查）
python3 launch/tools/envctl.py status --net

# 2. 输出脱敏 JSON（可直接接入 Persona 多机状态看板）
python3 launch/tools/envctl.py status --json

# 3. 启动临时本地只读 Web 看板（仅监听 127.0.0.1:8765，按 Ctrl+C 退出，无后台常驻）
python3 launch/tools/envctl.py dashboard
```

> Windows 上若 `python3` 未指向正式 Python，直接将上述命令中的 `python3` 替换为 `python`。

### 3.2 第二步：仓库外安全备份（Unix 修改配置前必做）

修改本机配置文件前，先将已有配置备份到仓库外（目录 `700`，敏感文件 `600`）：

```bash
backup_dir="$HOME/.config/silk-hub/backups/$(date +%Y%m%d-%H%M%S)"
umask 077
mkdir -p "$backup_dir" && chmod 700 "$backup_dir"
for f in \
  "$HOME/.zshrc" "$HOME/.zprofile" "$HOME/.zshenv" "$HOME/.bashrc" "$HOME/.profile" \
  "$HOME/.gitconfig" "$HOME/.gitignore_global" "$HOME/.ssh/config" "$HOME/.tmux.conf" \
  "$HOME/.config/mise/config.toml" \
  "$HOME/.config/gh/config.yml" "$HOME/.config/gh/hosts.yml" \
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

### 3.3 第三步：预览计划并按当前平台执行安装

```bash
# 1. 预览必装项的官方安装计划（自动跳过已健康安装的工具；加 --all 包含 Go/Docker/Magpie 等可选项）
python3 launch/tools/envctl.py plan
python3 launch/tools/envctl.py plan --all

# 2. 按当前系统自动执行缺失的必装项（自动串联 git lfs install、macOS iTerm2 Profile、VS Code core.editor 与 duti 绑定）
python3 launch/tools/envctl.py install

# 3. 按需单独安装指定工具（支持逗号分隔）
python3 launch/tools/envctl.py install --only codex,claude
python3 launch/tools/envctl.py install --only gcloud,colab,gwscli,rclone
python3 launch/tools/envctl.py install --only magpie
```

- 标记为 **`[跳过]`**：已安装且健康，默认复用，不重复安装（需要覆盖时才显式加 `--force`）。
- 标记为 **`[手动]`**：当前平台需人工交互或按仓库引导手工完成（如 Linux Docker Engine 仓库配置、Linux Go tarball、Mihomo 订阅导入），工具会直接给出对应文档指引，不伪装执行。
- 标记为 **`[阻断]`**：检测到多来源 PATH 冲突或 `~/.local/bootstrap-node` 残留时拒绝自动升级，需先清理冲突。

> macOS 工作站若习惯一次性拉齐全部 Homebrew 包，也可在装好 Homebrew 后直接运行 `brew bundle --file=launch/config/Brewfile`，再用 `envctl.py install --only iterm2,code,duti,claude` 补齐后置配置与官方原生工具。

### 3.4 自动化编排扩展契约（供 Agent / 封装脚本遵守）

- **独立可选开关**：`Git/SSH`、`gh` 登录、**Persona 角色（`hub` / `node` / `manager` / 跳过）**、**Google 生态 CLI（`gcloud` / `colab` / `gwscli` / `rclone`）**、`Docker`、`Go`、`Magpie`、代理（按 `4/4` 探针自动判定）、`mise`（默认关闭）彼此解耦。
- **幂等与断点续跑**：所有自动写入的 Shell / SSH 片段使用 `# >>> silk-hub ... >>>` 成对边界标记；封装全自动脚本时在 `~/.config/silk-hub/state.json`（权限 `600`，严禁存凭据）记录步骤状态，遇人工交互节点暂停并支持续跑。

---

## 4. 平台前置、人工介入与专项分册

除 `envctl.py` 可自动完成的工具安装外，以下环节涉及系统前置、交互授权或专项配置，按需跳转执行：

### 4.1 平台前置与按需代理

- **macOS 前置（需弹窗确认）**：确认 `xcode-select -p` 已就绪（缺失时运行 `xcode-select --install`）；按需安装 [Homebrew](https://brew.sh/) 并写入 `~/.zprofile`：

```bash
if ! command -v brew >/dev/null 2>&1 && [ ! -x /opt/homebrew/bin/brew ] && [ ! -x /usr/local/bin/brew ]; then
  /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
fi
touch "$HOME/.zprofile"
if ! grep -q '# >>> silk-hub homebrew >>>' "$HOME/.zprofile"; then
cat >> "$HOME/.zprofile" <<'EOF_BREW_ZPROFILE'

# >>> silk-hub homebrew >>>
if [ -x /opt/homebrew/bin/brew ]; then
  eval "$(/opt/homebrew/bin/brew shellenv)"
elif [ -x /usr/local/bin/brew ]; then
  eval "$(/usr/local/bin/brew shellenv)"
fi
# <<< silk-hub homebrew <<<
EOF_BREW_ZPROFILE
fi
eval "$(/opt/homebrew/bin/brew shellenv 2>/dev/null || /usr/local/bin/brew shellenv)"
```

- **外网分流（按 `status --net` 结果）**：`4/4` 全通**直接跳过代理**；直连受限时按 [代理软件与订阅配置](./Proxy.md) 接入已有代理或部署 Clash Verge Rev / Mihomo 后再继续。
- **macOS `node@24` keg-only 提醒**：Homebrew 的 `node@24` 不会自动链到 `$HOMEBREW_PREFIX/bin`，由 [Zsh.md 第 8 节](./Zsh.md#_8-写入-zshenv-与-zshrc) 自动将 `$HOMEBREW_PREFIX/opt/node@24/bin` 与 `$HOMEBREW_PREFIX/opt/python@3.12/libexec/bin` 写入交互与非交互 PATH。

### 4.2 Git 身份、SSH 密钥与 GitHub CLI（`gh`）授权（可选，需人工交互）

#### 4.2.1 Git 身份与全局忽略

先检查是否已有身份，不从登录名猜测：

```bash
git config --global --get user.name || true
git config --global --get user.email || true
```

缺失时写入用户确认的值与全局忽略（`git lfs install` 已由 `envctl.py` 自动执行，此处可幂等复核）：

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

#### 4.2.2 SSH 密钥

若本机尚无 `ed25519` 密钥，暂停交由人工交互生成并设置口令（macOS 随后用 `ssh-add --apple-use-keychain ~/.ssh/id_ed25519` 托管进 Keychain）：

```bash
[ -e "$HOME/.ssh/id_ed25519" ] || ssh-keygen -t ed25519 -C "$GIT_USER_EMAIL"
mkdir -p "$HOME/.ssh" && chmod 700 "$HOME/.ssh"
touch "$HOME/.ssh/config" && chmod 600 "$HOME/.ssh/config"
if ! grep -q '# >>> silk-hub ssh >>>' "$HOME/.ssh/config"; then
  if [ "$(uname -s)" = "Darwin" ]; then
    printf '\n# >>> silk-hub ssh >>>\nHost *\n  AddKeysToAgent yes\n  UseKeychain yes\n  IdentitiesOnly yes\n  ServerAliveInterval 30\n  ServerAliveCountMax 3\n# <<< silk-hub ssh <<<\n' >> "$HOME/.ssh/config"
  else
    printf '\n# >>> silk-hub ssh >>>\nHost *\n  IdentitiesOnly yes\n  ServerAliveInterval 30\n  ServerAliveCountMax 3\n# <<< silk-hub ssh <<<\n' >> "$HOME/.ssh/config"
  fi
fi
```

#### 4.2.3 GitHub CLI（`gh`）登录、公钥上传与凭据关联

`gh` 二进制已由 `envctl.py install` 按当前平台官方渠道必装（可单独执行 `python3 launch/tools/envctl.py install --only gh` 补齐）。若本机需要通过 CLI 管理 Issue / PR、上传 SSH 公钥或免密操作 HTTPS 仓库，按下面任一方式完成登录（需人工介入）：

1. **方式 1 · 浏览器 OAuth 设备码登录（推荐，桌面与无浏览器 Linux 服务器通用）**：

```bash
# 已登录则跳过；-p ssh 会自动探测 ~/.ssh/id_ed25519.pub 并提示一键上传到 GitHub
# 无浏览器 Linux 服务器无需本机开浏览器：在手机或个人电脑打开提示的 https://github.com/login/device 输入 8 位设备码即可
gh auth status || gh auth login -h github.com -p ssh --web
```

2. **方式 2 · 无交互 / Personal Access Token 登录（可选，Classic PAT 至少需要 `repo`、`read:org`、`gist` 权限）**：

```bash
printf '请输入 GitHub Classic PAT（输入时不回显）: '
stty -echo; IFS= read -r GH_PAT_INPUT; stty echo; printf '\n'
printf '%s\n' "$GH_PAT_INPUT" | gh auth login -h github.com --with-token
unset GH_PAT_INPUT
```

3. **协议统一、凭据助手与公钥补传**：

```bash
# 统一默认 Git 协议（未配置 SSH 时可改为 https），并注册 gh 为 Git 凭据助手
gh config set git_protocol ssh
gh auth setup-git

# 若登录时跳过了自动上传公钥，且本机已生成 ~/.ssh/id_ed25519.pub，可一键补传：
# （若提示缺少 admin:public_key 权限，先执行：gh auth refresh -h github.com -s admin:public_key）
gh ssh-key add "$HOME/.ssh/id_ed25519.pub" --title "$(hostname)-ed25519"
```

4. **验收与安全提示**：

```bash
gh --version
gh auth status
gh api user -q .login
# SSH 通道连通性验收（返回含 "successfully authenticated" 即表示通过；ssh -T 正常退出码为 1）
ssh -T git@github.com || true
```

- **代理与环境**：受限网络下 `gh` 会继承当前终端的 `HTTPS_PROXY` / `NO_PROXY`；如用于自动化脚本或 Fine-grained PAT，也可通过环境变量 `GH_TOKEN` 注入。
- **凭据隔离**：macOS / Windows 默认将 Token 存进系统钥匙串，无钥匙串的 Linux 会回退写入 `~/.config/gh/hosts.yml`（权限 `600`）；该文件属于敏感凭据，**严禁**同步到仓库或贴入交接报告。

### 4.3 Zsh 生态、终端外观与客户端人工收尾

- **macOS / Linux Zsh 生态**：按 [Zsh 环境配置](./Zsh.md) 安装 Oh My Zsh、Powerlevel10k（配套「海上生明月」`.p10k.zsh`）、3 插件、Nerd Font 与交互/非交互 PATH。
- **macOS iTerm2 与 Xcodes 人工提示**：
  - 若运行 `envctl.py install` 时 iTerm2 正在运行，请按 **`⌘Q` 完全退出后重开**，使已导入的「海上生明月」Dynamic Profile（`MesloLGSNerdFontMono-Regular` + 深色主题）生效。
  - 使用 `xcodes install <版本>` 或 `/Applications/Xcodes.app` 下载 Xcode 时需人工登录 Apple ID，初始化阶段装好管理器即可。
- **桌面常用应用登录断点（macOS / Windows）**：QQ、微信与 Steam 安装完成后均支持应用内自更新；首次启动需要人工完成扫码登录或 Steam Guard 验证，初始化阶段安装到位即完成自动化部分。
- **Windows 客户端人工收尾**：按 [Windows 基础环境](./windows/Basic/Windows.md) 在系统 **设置 › 应用 › 默认应用** 将常见文本/代码后缀关联到 Visual Studio Code，并按需配置 PowerShell `$PROFILE` 的 `$env:EDITOR`、JDK / Make / Neo4j。

### 4.4 AI CLI 收口、Agent Skills 同步与按需 Magpie 网关

- Codex / Claude Code 的三层归属排查、清理 `~/.local/bootstrap-node` 以及可选 Magpie 网关接入，统一见专项手册 [AI CLI 与 Magpie 模型网关](./AI-CLI.md)。
- 装好 AI CLI 后，运行 `python3 launch/tools/envctl.py skills status` 与 `skills sync` 同步仓库精选的 3 个高信噪比 Skill（`engineering-quality`、`frontend-design`、`web-verification`），并按需引入 `launch/config/global-agents-rules.md` 通用工程规则，详见 [Agent Skills 与工程规范](./Skills.md)。

### 4.5 Docker（可选）与服务器/工作站持久化底座

- **Docker**：
  - macOS / Windows 直接通过 `envctl.py install --only docker` 安装 Docker Desktop，首次打开由人工确认弹窗；
  - Linux Ubuntu / Debian 按官方仓库安装 Docker Engine：

```bash
. /etc/os-release
case "$ID" in
  ubuntu) docker_distro=ubuntu; docker_codename="${UBUNTU_CODENAME:-$VERSION_CODENAME}" ;;
  debian) docker_distro=debian; docker_codename="$VERSION_CODENAME" ;;
  *) printf '%s\n' '请参考当前发行版的 Docker 官方文档'; exit 1 ;;
esac
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL "https://download.docker.com/linux/$docker_distro/gpg" -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
printf 'Types: deb\nURIs: https://download.docker.com/linux/%s\nSuites: %s\nComponents: stable\nArchitectures: %s\nSigned-By: /etc/apt/keyrings/docker.asc\n' \
  "$docker_distro" "$docker_codename" "$(dpkg --print-architecture)" \
  | sudo tee /etc/apt/sources.list.d/docker.sources >/dev/null
sudo apt-get update && sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo systemctl enable --now docker
```

  - Linux Fedora 执行 `sudo curl -fsSL https://download.docker.com/linux/fedora/docker-ce.repo -o /etc/yum.repos.d/docker-ce.repo && sudo dnf install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin && sudo systemctl enable --now docker`。启用代理时同步配置 [Proxy.md Docker 代理](./Proxy.md#linux-docker-engine)。
- **Linux 持久化底座**：开启 `sudo loginctl enable-linger "$USER"`（防止退出 SSH 回收 `systemd --user` 服务），并按需生成基础 `~/.tmux.conf`（`mouse on`、`history-limit 50000`、`escape-time 10`）。
- **macOS 持久化底座**：确认 `~/.zprofile` 含 `brew shellenv`、SSH 私钥托管进 Keychain；执行长任务或充当远端节点时配合 `caffeinate -dimsu`。

### 4.6 Persona 服务部署（按角色确认，仅装服务）

- 开装前先与用户确认本机角色：**`hub` / `node` / `manager` / 跳过**；**全平台（含 macOS）均只安装后台常驻服务，不安装桌面客户端应用**，日常统一通过 Web 端访问。
- Linux / macOS 统一通过官方 `install.sh`（或 `personad manager join --install`）安装，Windows 仅支持作为 `node` 计划任务接入；各角色前置条件、配对/安装码流程与验收命令见专项手册 [Persona 服务部署（Hub / Node / Manager）](./Persona.md)。

### 4.7 Google 生态 CLI（GCP / Colab / Google 云盘，可选）

按需通过 `envctl.py` 一次拉齐（也可仅选其中几项；Windows 暂不支持官方 `colab`，可在 WSL 2 内安装）：

```bash
python3 launch/tools/envctl.py install --only gcloud,colab,gwscli,rclone
```

1. **GCP（`gcloud`）**：
   - 安装来源：macOS 走 `brew install --cask gcloud-cli`，Linux 走官方独立安装器（`~/.local/google-cloud-sdk` + `~/.local/bin/gcloud`），Windows 走 `winget install -e --id Google.CloudSDK`。
   - 人工登录与项目绑定：

```bash
gcloud auth login
gcloud auth application-default login
gcloud config set project <PROJECT_ID>
gcloud auth list && gcloud config list
```

2. **Google Colab（`colab`）**：
   - 安装来源：macOS / Linux 统一通过本手册必装的 `uv` 安装官方 `google-colab-cli`（`uv tool install google-colab-cli`，升级 `uv tool upgrade google-colab-cli`）。
   - 认证与验收：首次执行 `colab new` / `colab usage` 会走浏览器 OAuth2 登录；若希望复用 GCP ADC 认证（`--auth adc`），先授权 Colab Scope：

```bash
gcloud auth application-default login \
  --scopes=openid,https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/userinfo.email,https://www.googleapis.com/auth/colaboratory
colab version && colab usage
```

3. **Google 云盘（双工具互补，按场景选用）**：
   - **`gwscli`（Google 官方 Workspace CLI，适合 Drive / Gmail / Calendar 检索、结构化 JSON 与 Agent 自动化）**：通过 `dl.google.com/workspace-cli` 官方脚本安装；`gwscli auth setup` 与 `gwscli auth login` 需在人工交互终端完成（无头脚本会阻塞）：

```bash
gwscli auth setup
gwscli auth login
gwscli drive files list --format table
```

   - **`rclone`（适合 Google Drive 大文件同步、批量传输与本地挂载）**：通过 Homebrew / 官方脚本 / `winget` 安装；运行 `rclone config` 新增 `drive` 远端（建议填入自建 Google Cloud OAuth Client ID，避开公共配额限流），随后用 `rclone lsd gdrive:` 验收。

- **凭据隔离**：`~/.config/gcloud/`、`~/.gwscli/`、`~/.config/rclone/rclone.conf` 与 `~/.colab-cli-oauth-config.json` 均含 OAuth 令牌，仅保留在本机，**严禁**写入仓库或贴入交接报告。

---

## 5. 四维验收、脱敏交接与日常升级

### 5.1 四维验收清单

每项检查结果必须且仅能归类为四种状态：**`通过`** / **`按选项跳过`** / **`待人工操作`** / **`失败`**。

1. **维度 1 · 命令来源与版本**：运行 `python3 launch/tools/envctl.py status` 与 `skills status`，确认无 `MISSING` / `CONFLICT` / `BELOW_MIN`，且 `GitLFS钩子=已启用`、`bootstrap-node` 干净、精选 Skills 已对齐；macOS 另核验 `iTerm2主题=已导入`、`Meslo字体=有`、`duti -x txt` 与 `xcodes version`；Linux/macOS 运行 `claude doctor`。
2. **维度 2 · Shell 与服务持久化**：
   - `zsh -n ~/.zshenv && zsh -n ~/.zshrc && zsh -n ~/.p10k.zsh`
   - 非交互 `zsh -c 'command -v node && command -v python3 && command -v uv && command -v gh && command -v codex && command -v claude'` 与交互登录 `zsh -lic 'print -r -- "$ZSH_THEME"; whence -w p10k'`
   - Linux 查 `loginctl show-user "$USER" -p Linger`；启用了 Persona 服务（按角色查 `personad hub doctor` / `persona-link status` / `personad node doctor` / `personad manager status`）或 Mihomo / Magpie 时查对应服务状态。
3. **维度 3 · 账号授权**：核实 `git config --global user.name/email`、SSH 连通（`ssh -T git@github.com` / `git ls-remote`）、`gh auth status`（对应 `envctl.py status` 的 `gh授权` 状态）、按需启用的 Google CLI（`gcloud auth list` / `colab usage` / `gwscli` / `rclone lsd`）、Magpie 绑定与 macOS Xcodes Apple ID（未登录即记 `待人工操作`，不伪装通过）。
4. **维度 4 · 真实请求**：启用 `gh` 登录时跑 `gh api user -q .login`；启用 Docker 时跑 `docker run --rm hello-world`；双 AI CLI 按 [AI-CLI.md 第 4 节](./AI-CLI.md#_4-真实请求冒烟验收) 执行最小真实对话冒烟。

### 5.2 脱敏交接报告模板

报告中**严禁出现** API Key、Token、订阅 URL、备份口令、私钥或带密钥的 Magpie Web 登录链接：

```text
## 新设备初始化交接报告
- 设备与策略：<OS / 架构>｜路线：<默认平台原生 / 附录 A mise>｜备份目录：<~/.config/silk-hub/backups/...>
- 选定渠道：Node=<来源>｜Python=<来源>｜Codex=<来源>｜Claude=<来源>｜Zsh=<OMZ+P10k 或不适用>

### 1. 命令来源与版本
- [通过 / 按选项跳过 / 待人工操作 / 失败] envctl.py status 汇总、Git LFS 钩子与单来源核验
- [状态] 客户端项（macOS / Windows）：VS Code 默认文本编辑器与 QQ / 微信 / Steam；macOS 另核验 iTerm2 深色 Profile（若运行中已提示 ⌘Q 重启）与 Xcodes

### 2. Shell 与服务持久化
- [状态] 交互/非交互 PATH、Powerlevel10k 与字体
- [状态] Linux linger + environment.d + tmux / macOS Keychain + launchd / Persona 服务角色与状态 / 代理状态

### 3. 账号授权
- [状态] Git 身份与 SSH / gh auth status / Google CLI（若启用） / Codex·Claude·Magpie 模型绑定 / Xcodes Apple ID

### 4. 真实请求
- [状态] 网络层探针（X/4）｜gh api user（若启用）｜Docker hello-world｜Magpie 健康检查｜codex exec 与 claude -p 真实回复

### 待人工操作清单
- <逐条列出需要机主后续完成的交互项及复检命令>
```

### 5.3 日常升级与回退

日常直接由 `envctl.py` 按每个工具实际探测到的官方渠道统一预览与升级（遇多来源冲突自动阻断）：

```bash
python3 launch/tools/envctl.py upgrade --dry-run
python3 launch/tools/envctl.py upgrade
# Zsh 生态另行升级（详见 Zsh.md 第 12 节）：
omz update
```

也可直接调用底层渠道命令：macOS `brew update && brew upgrade && brew upgrade --cask codex xcodes-app`（iTerm2 / VS Code 支持应用内自更新）；Ubuntu `sudo apt-get update && sudo apt-get upgrade -y`；Fedora `sudo dnf upgrade -y`；Windows `winget upgrade --all`；原生 `claude update` / `uv self update` / `pnpm self-update` / `magpie update`。

---

## 附录 A：可选多版本管理方案（`mise`）

大多数机器采用主文默认渠道即可，**不需要安装 `mise`**。仅当需要按项目目录自动切换多个 Node / Python / Go 版本、严格锁定团队精确版本或跨多机复现同一清单时，再启用本附录：

1. **单来源互斥**：由 `launch/config/mise.toml` 接管的运行时与跨平台 CLI，不要再用 Homebrew / NodeSource / `winget` / 独立脚本重复安装；AI CLI 仍建议保留 [AI-CLI.md](./AI-CLI.md) 的官方渠道。
2. **安装与启用**：

```bash
# macOS 也可改用 brew install mise（二选一不混装）
if ! command -v mise >/dev/null 2>&1 && [ ! -x "$HOME/.local/bin/mise" ]; then
  curl -fsSL https://mise.run | sh
fi
export PATH="$HOME/.local/bin:$HOME/.local/share/mise/shims:$PATH"
mkdir -p "$HOME/.config/mise"
[ -e "$HOME/.config/mise/config.toml" ] || cp launch/config/mise.toml "$HOME/.config/mise/config.toml"
mise install && mise ls
```

3. **Shell 集成与升级**：按 [Zsh.md 第 8.3 节](./Zsh.md#_8-3-进阶-仅在启用-mise-时调整-path) 补充 `mise/shims` 到 `.zshenv` 并在 `.zshrc` 激活；日常升级用 `mise self-update && mise up`。

安装命令与上游渠道于 2026-12-04 核对；新设备执行时以各软件当前官方文档与实际帮助为准。
