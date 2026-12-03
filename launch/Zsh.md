# Zsh 环境配置（Linux / macOS）

> 目标：在 Linux / macOS 上完成 Zsh、Oh My Zsh、Powerlevel10k（仓库配套「海上生明月」`.p10k.zsh`）、常用插件、Nerd Font，以及按**是否启用 `mise`** 分流设计的交互与非交互 Shell PATH 配置。

本篇的 Zsh 主题、插件与字体配置**与运行时（Node / Python / Go）的安装方式完全解耦**：

- 无论你采用 [Environment.md 第 7.1 节](./Environment.md#_7-1-路线-a-默认平台原生渠道-use-mise-false) 的**默认平台渠道**（macOS Homebrew / Linux 官方渠道），还是采用 [Environment.md 第 7.2 节](./Environment.md#_7-2-路线-b-可选-mise-多版本方案-use-mise-true) 的**可选 `mise` 路线**，第 1–5 节与第 9–10 节步骤完全一致，只需在第 8 节按本机是否启用 `mise` 选择对应的 PATH 配置块。
- 按 [Environment.md](./Environment.md) 执行时，先完成其第 5–7.2 节，再执行本篇第 1–11 节；验收通过后返回主手册第 8 节完成 AI CLI 单来源收口。
- 已有 Shell 配置块或 `nvm`/`pyenv`/`conda` 时按需兼容保留，不整文件覆盖；Git 克隆目标目录已存在时先检查远端与状态，不重复 clone。

> 网络说明：Oh My Zsh、Powerlevel10k 与插件仓库位于 GitHub。若第 5 节探测外网不可直连，请先完成 [代理软件与订阅配置](./Proxy.md)。

## 最终目录结构

```text
~
├── .oh-my-zsh/
│   └── custom/
│       ├── themes/powerlevel10k/
│       └── plugins/
│           ├── zsh-autosuggestions/
│           ├── zsh-syntax-highlighting/
│           └── zsh-completions/
├── .local/
│   ├── bin/                     # 官方原生安装器入口（claude、Linux codex、uv、zoxide、magpie、可选 mise）
│   └── share/
│       ├── pnpm/                # Linux 独立版 pnpm（macOS 默认在 Homebrew）
│       └── mise/shims/          # 仅启用 mise 时存在
├── .fzf/bin/                    # 仅 Linux 官方 Git 版 fzf 存在
├── .config/
│   ├── mise/config.toml         # 仅启用 mise 时存在
│   └── life-note/proxy.env      # 仅启用代理时存在
├── .zshenv                      # 非交互与交互 Shell 均读取（承载基础 PATH）
├── .zprofile                    # 登录 Shell 读取（macOS 承载 brew shellenv）
├── .zshrc                       # 交互 Shell 主题、插件与按需 mise 激活
└── .p10k.zsh
```

## 1. 确认基础依赖

复用主手册已安装的底座工具，缺失时按系统补齐：

Debian / Ubuntu：

```shell
sudo apt-get update
sudo apt-get install -y git curl wget zsh
```

Fedora / RHEL：

```shell
sudo dnf install -y git curl wget zsh
```

Arch Linux：

```shell
sudo pacman -S --noconfirm git curl wget zsh
```

macOS 使用系统自带 `/bin/zsh`，通过 Homebrew 补齐依赖：

```shell
brew install git wget
```

确认 `zsh` 可用：

```shell
zsh --version
command -v zsh
```

## 2. 设置默认 Shell

当前用户：

```shell
chsh -s "$(command -v zsh)"
```

指定用户：

```shell
sudo chsh -s "$(command -v zsh)" username
```

Linux 也可使用 `sudo usermod --shell "$(command -v zsh)" username`。核验默认 Shell：

```shell
if command -v getent >/dev/null 2>&1; then
  getent passwd "$USER"
elif [[ "$(uname -s)" == Darwin ]]; then
  dscl . -read "/Users/$(id -un)" UserShell
fi
```

默认 Shell 通常需重新登录后生效。

## 3. 安装 Oh My Zsh

使用 `unattended` 模式安装，避免安装脚本中断当前流程或覆盖已有 `.zshrc`：

```shell
if [ ! -d "$HOME/.oh-my-zsh" ]; then
  RUNZSH=no CHSH=no KEEP_ZSHRC=yes \
  sh -c "$(curl -fsSL https://raw.githubusercontent.com/ohmyzsh/ohmyzsh/master/tools/install.sh)" "" --unattended
fi
```

安装目录：`~/.oh-my-zsh`。

## 4. 安装 Powerlevel10k

```shell
P10K_DIR="${ZSH_CUSTOM:-$HOME/.oh-my-zsh/custom}/themes/powerlevel10k"
if [ ! -d "$P10K_DIR" ]; then
  git clone --depth=1 https://github.com/romkatv/powerlevel10k.git "$P10K_DIR"
fi
```

主题名称：`powerlevel10k/powerlevel10k`。

## 5. 安装 Zsh 插件

```shell
CUSTOM="${ZSH_CUSTOM:-$HOME/.oh-my-zsh/custom}/plugins"
mkdir -p "$CUSTOM"

[ -d "$CUSTOM/zsh-autosuggestions" ] || git clone https://github.com/zsh-users/zsh-autosuggestions "$CUSTOM/zsh-autosuggestions"
[ -d "$CUSTOM/zsh-syntax-highlighting" ] || git clone https://github.com/zsh-users/zsh-syntax-highlighting "$CUSTOM/zsh-syntax-highlighting"
[ -d "$CUSTOM/zsh-completions" ] || git clone https://github.com/zsh-users/zsh-completions "$CUSTOM/zsh-completions"
```

## 6. 确认 `fzf` 与 `zoxide` 就绪（不绑定运行时渠道）

`.zshrc` 会按需集成 `fzf`（需 `>= 0.48` 才支持 `fzf --zsh`）和 `zoxide`，两者与运行时安装方式无关，只要通过以下**任一单一渠道**装好即可：

- **macOS 默认**：`brew install fzf zoxide`
- **Linux 默认**：官方 `~/.fzf/install --bin` 与 `curl -sSfL https://raw.githubusercontent.com/ajeetdsouza/zoxide/main/install.sh | sh`
- **可选 `mise` 路线**：`mise install`（已由 `launch/config/mise.toml` 托管）

确认版本号与路径：

```bash
fzf --version
zoxide --version
```

## 7. 归档并迁移已有 Shell 配置

修改 `.zshenv` / `.zshrc` 前，先归档原有 Shell 文件中的环境变量、代理、别名与已有版本管理器，仅保存在本机，不写入仓库或报告：

```shell
umask 077
mkdir -p "$HOME/.config/shell-migration"
chmod 700 "$HOME/.config/shell-migration"

for file in \
  "$HOME/.bashrc" \
  "$HOME/.bash_profile" \
  "$HOME/.profile" \
  "$HOME/.zshrc" \
  "$HOME/.zprofile" \
  "$HOME/.zshenv" \
  /etc/profile \
  /etc/bashrc \
  /etc/profile.d/*.sh
do
  [ -r "$file" ] || continue
  {
    echo
    echo "===== $file ====="
    sed -n '1,240p' "$file"
  } >> "$HOME/.config/shell-migration/before-zsh.txt"
done
```

检索需要迁移的既有配置：

```shell
grep -nEi \
  'http_proxy|https_proxy|all_proxy|no_proxy|proxy|export PATH|PATH=|alias |function |MISE|NVM_DIR|PNPM_HOME|CONDA|JAVA_HOME|GOPATH|GOROOT|PYENV|RUSTUP|EDITOR|LANG|LC_|SSH_AUTH_SOCK|GPG_TTY' \
  "$HOME/.config/shell-migration/before-zsh.txt"
```

迁移原则：

- 代理变量统一收敛到 `~/.config/life-note/proxy.env`（仅在需要代理时存在）。
- 已有且决定**继续复用**的版本管理器（如旧机上的 `nvm`、`pyenv`、`conda`、`rustup`）保留其初始化块；若已迁入平台原生渠道或 `mise`，避免保留冲突的旧 PATH。
- 机器特有的别名、函数和变量放到 `.zshrc` 的 `Local environment` 区域。

## 8. 写入 `.zshenv` 与 `.zshrc`（按是否启用 `mise` 分流 PATH）

Zsh 的三个配置文件职责分明：

- **`~/.zshenv`**：**所有 Zsh 进程均读取**（含 `ssh host 'command'`、定时任务、Agent 非交互子进程），只放轻量 `PATH` 与基础环境变量，不放耗时插件。
- **`~/.zprofile`**：**登录 Shell 读取**（macOS 在此调用 `brew shellenv`）。
- **`~/.zshrc`**：**交互 Shell 读取**，负责 Oh My Zsh、Powerlevel10k、补全、插件、`fzf`、`zoxide` 与按需 `mise activate zsh`。

### 8.1 非交互与基础 PATH：`~/.zshenv`（二选一）

#### 分支 A：默认路线（未启用 `mise`）

按平台自动拼接实际存在的路径——重点包含 macOS keg-only `node@24` 与 `python@3.12`、`~/.local/bin`（`claude`、Linux `codex`、`uv`、`zoxide`、`magpie`、`mihomo`）、Linux 独立版 `pnpm` 与 `fzf`，以及按需的 Go 路径：

```shell
touch "$HOME/.zshenv"
if ! grep -q '# >>> life-note path >>>' "$HOME/.zshenv"; then
cat >> "$HOME/.zshenv" <<'EOF_ZSHENV_DEFAULT'

# >>> life-note path >>>
export PNPM_HOME="$HOME/.local/share/pnpm"
typeset -U path
_ln_paths=(
  "$HOME/.local/bin"
  "$PNPM_HOME"
  "$HOME/.fzf/bin"
  "$HOME/bin"
)
if [[ -d /opt/homebrew ]]; then
  _ln_paths+=(
    "/opt/homebrew/opt/node@24/bin"
    "/opt/homebrew/opt/python@3.12/libexec/bin"
    "/opt/homebrew/bin"
    "/opt/homebrew/sbin"
  )
elif [[ -d /usr/local/Homebrew ]]; then
  _ln_paths+=(
    "/usr/local/opt/node@24/bin"
    "/usr/local/opt/python@3.12/libexec/bin"
    "/usr/local/bin"
    "/usr/local/sbin"
  )
fi
[[ -d /usr/local/go/bin ]] && _ln_paths+=("/usr/local/go/bin")
[[ -d "$HOME/go/bin" ]] && _ln_paths+=("$HOME/go/bin")
path=($_ln_paths $path)
unset _ln_paths
export PATH
# <<< life-note path <<<
EOF_ZSHENV_DEFAULT
fi
```

#### 分支 B：启用 `mise` 路线（多版本管理）

将 `$HOME/.local/share/mise/shims` 置于平台包管理器路径之前（紧随 `$HOME/.local/bin` 之后），确保非交互 Shell 也能稳定命中 `mise` 锁定的运行时与 CLI 版本：

```shell
touch "$HOME/.zshenv"
if ! grep -q '# >>> life-note path >>>' "$HOME/.zshenv"; then
cat >> "$HOME/.zshenv" <<'EOF_ZSHENV_MISE'

# >>> life-note path >>>
export PNPM_HOME="$HOME/.local/share/pnpm"
typeset -U path
_ln_paths=(
  "$HOME/.local/bin"
  "$HOME/.local/share/mise/shims"
  "$PNPM_HOME"
  "$HOME/bin"
)
if [[ -d /opt/homebrew ]]; then
  _ln_paths+=("/opt/homebrew/bin" "/opt/homebrew/sbin")
elif [[ -d /usr/local/Homebrew ]]; then
  _ln_paths+=("/usr/local/bin" "/usr/local/sbin")
fi
path=($_ln_paths $path)
unset _ln_paths
export PATH
# <<< life-note path <<<
EOF_ZSHENV_MISE
fi
```

> 后续在同一台机器上切换「是否启用 `mise`」时，直接用对应分支替换 `# >>> life-note path >>>` ... `# <<< life-note path <<<` 块即可，无需重做其余 Zsh 配置。

### 8.2 交互 Shell：`~/.zshrc`

写入前先备份：

```shell
cp -a "$HOME/.zshrc" "$HOME/.zshrc.bak.$(date +%Y%m%d%H%M%S)" 2>/dev/null || true
```

以下 `.zshrc` 模板**同时兼容默认路线与可选 `mise` 路线**（未安装 `mise` 时条件块自动跳过；macOS 启用 `brew shellenv` 后再确保 `node@24`/`python@3.12` 位于 Homebrew 默认 bin 之前）：

```shell
# Powerlevel10k instant prompt is disabled for stable rendering in remote terminals.

# ----- Homebrew (macOS) -----
if [[ -x /opt/homebrew/bin/brew ]]; then
  eval "$(/opt/homebrew/bin/brew shellenv)"
elif [[ -x /usr/local/bin/brew ]]; then
  eval "$(/usr/local/bin/brew shellenv)"
fi

# ----- Interactive PATH alignment -----
export CONDA_AUTO_ACTIVATE_BASE=false
export PNPM_HOME="$HOME/.local/share/pnpm"
typeset -U path
if [[ -n "${HOMEBREW_PREFIX:-}" ]] && ! command -v mise &>/dev/null; then
  [[ -d "$HOMEBREW_PREFIX/opt/node@24/bin" ]] && path=("$HOMEBREW_PREFIX/opt/node@24/bin" $path)
  [[ -d "$HOMEBREW_PREFIX/opt/python@3.12/libexec/bin" ]] && path=("$HOMEBREW_PREFIX/opt/python@3.12/libexec/bin" $path)
fi
path=("$HOME/.local/bin" "$PNPM_HOME" $path)
export PATH

# ----- Oh My Zsh -----
export ZSH="$HOME/.oh-my-zsh"
if [[ -o interactive && ( -t 0 || -t 1 ) ]]; then
  ZSH_THEME="powerlevel10k/powerlevel10k"
else
  ZSH_THEME=""
fi
ZSH_DISABLE_COMPFIX="true"
zstyle ':omz:update' mode disabled

if [[ -d "$ZSH/custom/plugins/zsh-completions/src" ]]; then
  fpath=("$ZSH/custom/plugins/zsh-completions/src" $fpath)
fi

zstyle ':completion:*' menu select
zstyle ':completion:*' group-name ''
zstyle ':completion:*' verbose yes
zstyle ':completion:*' matcher-list 'm:{a-zA-Z}={A-Za-z}'
zstyle ':completion:*:cd:*' tag-order local-directories path-directories
zstyle ':completion:*' select-prompt '%SScrolling active: current selection at %p%s'
zstyle ':completion:*' list-prompt '%SAt %p: hit TAB for more, or the character to insert%s'

setopt AUTO_LIST
setopt AUTO_MENU
setopt LIST_TYPES
setopt COMPLETE_IN_WORD
setopt AUTO_PARAM_SLASH

plugins=(
  git
  zsh-completions
  zsh-autosuggestions
  web-search
  jsontools
  copypath
  zsh-syntax-highlighting
)

source "$ZSH/oh-my-zsh.sh"
bindkey '^I' expand-or-complete

# ----- Optional mise activation (only active when mise is installed) -----
if command -v mise &>/dev/null; then
  eval "$(mise activate zsh)"
fi

# ----- fzf (native zsh integration, requires fzf >= 0.48) -----
if [[ -o interactive && -t 0 && -t 1 ]] && command -v fzf &>/dev/null; then
  export FZF_DEFAULT_OPTS='--height 40% --layout=reverse --border'
  source <(fzf --zsh)
fi

# ----- Powerlevel10k -----
[[ -o interactive && ( -t 0 || -t 1 ) && -r "$HOME/.p10k.zsh" ]] && source "$HOME/.p10k.zsh"

# ----- Local environment migrated from previous shell -----
[[ -r "$HOME/.config/life-note/proxy.env" ]] && source "$HOME/.config/life-note/proxy.env"
# Put host-specific settings from ~/.bashrc, ~/.bash_profile, ~/.profile and
# /etc/profile.d/*.sh here. Keep values consistent with the previous shell.

# Useful aliases
alias ll='ls -alF'
alias la='ls -A'
alias l='ls -CF'
alias grep='grep --color=auto'

# Keep zoxide last so its shell hook stays registered after all framework setup.
command -v zoxide &>/dev/null && eval "$(zoxide init zsh)"
```

## 9. 写入 `.p10k.zsh`

写入前先备份：

```shell
cp -a "$HOME/.p10k.zsh" "$HOME/.p10k.zsh.bak.$(date +%Y%m%d%H%M%S)" 2>/dev/null || true
```

从本仓库根目录拼接配套的 Powerlevel10k 配置：

```shell
cat launch/config/p10k.zsh.part-* > "$HOME/.p10k.zsh"
chmod 0644 "$HOME/.p10k.zsh"
```

这份配置拆分保存在 `launch/config/p10k.zsh.part-*`，基于 Powerlevel10k `rainbow` 模板，覆盖为「海上生明月」配色：

```text
mainColor    #4D5CCB
bgColor      #181F34
surfaceColor #101523
linkColor    #9ABBFE
accentColor  #E4D29A
onMainColor  #FFFFFF
textColor    #A8B3D7
```

Git 状态配色：`clean #9ABBFE`、`modified #E4D29A`、`untracked #7F91E8`、`conflicted #B66A86`；`root@host` 采用 `#101523` 背景与 `#E4D29A` 文字。

## 10. 安装 Nerd Font（显示终端侧）

Powerlevel10k 配套使用 `MesloLGS NF`。字体安装在**渲染终端界面的本机**；SSH 连接远端服务器时，在发起 SSH 的电脑上安装和设置字体，服务器侧无需安装字体。

macOS：

```shell
brew install --cask font-meslo-lg-nerd-font
```

Linux 桌面：

```shell
mkdir -p ~/.local/share/fonts
cd ~/.local/share/fonts

curl -fLo "MesloLGS_NF_Regular.ttf" \
  https://github.com/romkatv/powerlevel10k-media/raw/master/MesloLGS%20NF%20Regular.ttf
curl -fLo "MesloLGS_NF_Bold.ttf" \
  https://github.com/romkatv/powerlevel10k-media/raw/master/MesloLGS%20NF%20Bold.ttf
curl -fLo "MesloLGS_NF_Italic.ttf" \
  https://github.com/romkatv/powerlevel10k-media/raw/master/MesloLGS%20NF%20Italic.ttf
curl -fLo "MesloLGS_NF_Bold_Italic.ttf" \
  https://github.com/romkatv/powerlevel10k-media/raw/master/MesloLGS%20NF%20Bold%20Italic.ttf

fc-cache -fv
```

VS Code 终端字体配置：

```json
{
  "terminal.integrated.fontFamily": "MesloLGS NF"
}
```

## 11. 验证

同时验证配置语法、**非交互 Shell**与**交互登录 Shell**的 PATH 解析：

```shell
zsh -n "$HOME/.zshenv"
zsh -n "$HOME/.zshrc"
zsh -n "$HOME/.p10k.zsh"

# 非交互 Shell（模拟 ssh host 'cmd' 与后台脚本）
zsh -c 'for t in node pnpm python3 uv fzf zoxide; do printf "%-8s %s\n" "$t" "$(command -v "$t" || echo missing)"; done'

# 交互登录 Shell
zsh -lic 'echo ok; fzf --version; zoxide --version; node -v; pnpm -v; python3 --version; uv --version'
test -r "$HOME/.p10k.zsh"
```

切换到新 Zsh 会话核验主题与插件：

```shell
exec zsh
```

```zsh
print -r -- "$ZSH_THEME"
whence -w p10k
print -rl -- $plugins
```

期望前两条输出 `powerlevel10k/powerlevel10k` 与 `p10k: function`，并确认提示符图标、`Ctrl-R`（`fzf`）、`z`（`zoxide`）、自动建议与语法高亮均正常。

## 12. 更新

Zsh 框架、主题与插件的更新与运行时无关，固定如下：

```shell
omz update
git -C "$HOME/.oh-my-zsh/custom/themes/powerlevel10k" pull --ff-only
for dir in \
  "$HOME/.oh-my-zsh/custom/plugins/zsh-autosuggestions" \
  "$HOME/.oh-my-zsh/custom/plugins/zsh-syntax-highlighting" \
  "$HOME/.oh-my-zsh/custom/plugins/zsh-completions"
do
  git -C "$dir" pull --ff-only
done
```

`fzf`、`zoxide` 及语言运行时的更新按本机选定渠道执行（参见 [Environment.md 第 11.3 节](./Environment.md#_11-3-日常升级与回退)）：

- **macOS 默认**：`brew update && brew upgrade`
- **Linux 默认**：`git -C "$HOME/.fzf" pull --ff-only && "$HOME/.fzf/install" --bin`、`zoxide` 重跑官方脚本、系统包管理器与各官方安装器
- **可选 `mise` 路线**：`mise self-update && mise up`
