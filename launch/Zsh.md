# Zsh 环境配置（Linux / macOS）

> 目标：在 Linux / macOS 上完成 Zsh、Oh My Zsh、Powerlevel10k、常用插件、`mise`（统一托管 `fzf`、`zoxide`、Node、Python、`uv` 等）与 Nerd Font 的完整配置。

按 [新设备开发环境配置](./Environment.md) 执行时，先完成其第 1–5.1 节（含 `mise` 与 `launch/config/mise.toml` 安装），再执行本篇第 1–11 节。验收完成后，返回该文档第 6 节安装原生版 Claude Code 并清理冷启动残留。

已有 Shell 配置块或旧 `nvm` 环境时可按需兼容保留；示例中的 `.zshrc` 只作为合并参考，不覆盖已有代理、凭据入口或其他工具的初始化。Git clone 目标目录已存在时先检查其远端和状态，不重复 clone。

> 网络说明：本篇的 Oh My Zsh、Powerlevel10k 与插件仓库位于 GitHub，建议先完成 [代理软件与订阅配置](./Proxy.md) 再执行。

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
│   ├── bin/
│   │   ├── mise
│   │   └── claude
│   └── share/mise/
│       ├── installs/
│       └── shims/
├── .config/
│   ├── mise/config.toml
│   └── life-note/proxy.env
├── .zshenv
├── .zshrc
└── .p10k.zsh
```

## 1. 安装基础依赖

复用新设备配置流程中已安装的基础工具，补齐缺少的依赖。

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

macOS 使用系统自带的 `/bin/zsh`。完成 Homebrew 安装后补充本篇依赖：

```shell
brew install git wget
```

确认 zsh：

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

Linux 也可使用：

```shell
sudo usermod --shell "$(command -v zsh)" username
```

确认结果：

```shell
if command -v getent >/dev/null 2>&1; then
  getent passwd "$USER"
elif [[ "$(uname -s)" == Darwin ]]; then
  dscl . -read "/Users/$(id -un)" UserShell
fi
```

默认 shell 通常需要重新登录后生效。

## 3. 安装 oh-my-zsh

使用 unattended 模式安装，避免安装脚本自动进入 zsh：

```shell
RUNZSH=no CHSH=no KEEP_ZSHRC=yes \
sh -c "$(curl -fsSL https://raw.githubusercontent.com/ohmyzsh/ohmyzsh/master/tools/install.sh)" "" --unattended
```

安装目录：`~/.oh-my-zsh`。

## 4. 安装 Powerlevel10k

```shell
git clone --depth=1 https://github.com/romkatv/powerlevel10k.git \
  "${ZSH_CUSTOM:-$HOME/.oh-my-zsh/custom}/themes/powerlevel10k"
```

主题名称：`powerlevel10k/powerlevel10k`。

## 5. 安装 zsh 插件

```shell
CUSTOM="${ZSH_CUSTOM:-$HOME/.oh-my-zsh/custom}/plugins"
mkdir -p "$CUSTOM"

git clone https://github.com/zsh-users/zsh-autosuggestions "$CUSTOM/zsh-autosuggestions"
git clone https://github.com/zsh-users/zsh-syntax-highlighting "$CUSTOM/zsh-syntax-highlighting"
git clone https://github.com/zsh-users/zsh-completions "$CUSTOM/zsh-completions"
```

插件列表后续写入 `.zshrc`：

```shell
plugins=(
  git
  zsh-completions
  zsh-autosuggestions
  web-search
  jsontools
  copypath
  zsh-syntax-highlighting
)
```

## 6. 确认 `mise` 托管工具（替代手装 `nvm`、`fzf`、`zoxide`）

如果按 [Environment.md 第 5.1 节](./Environment.md#_5-1-安装-mise-并应用统一清单) 完成了 `mise install`，那么 `fzf`、`zoxide`、`node`、`pnpm`、`python`、`uv`、`ripgrep`、`jq`、`gh` 与 `codex` 已全部就绪，无需再单独 `git clone` fzf、跑 `zoxide` 安装脚本或配置 `nvm` 懒加载。

如果单独执行本篇、尚未安装 `mise`，运行：

```bash
if ! command -v mise >/dev/null 2>&1 && [ ! -x "$HOME/.local/bin/mise" ]; then
  curl -fsSL https://mise.run | sh
fi
export PATH="$HOME/.local/bin:$HOME/.local/share/mise/shims:$PATH"
mkdir -p "$HOME/.config/mise"
[ -e "$HOME/.config/mise/config.toml" ] || cp launch/config/mise.toml "$HOME/.config/mise/config.toml"
mise install
```

验证关键 Shell 配套工具已就绪：

```bash
mise exec -- fzf --version
mise exec -- zoxide --version
mise exec -- node -v
mise exec -- pnpm -v
```

> 兼容说明：如果是在**已有 `nvm` 的旧设备**上只迁移 Zsh 界面，不需要强制卸载旧 `nvm`；保留原有 `nvm` 初始化块或按需切到 `mise` 均可（`mise` 原生兼容 `.nvmrc` 和 `.python-version`）。

## 7. 迁移已有 Shell 配置

写入新的 `.zshrc` 之前，先检查原有 shell 配置，把本机已有的环境变量、代理、别名、函数和路径迁移过去。

下面的归档块在 Bash 中执行，避免 Zsh 对空 glob 报错；归档可能包含私有环境变量，只保存在本机，不粘贴到报告或提交到仓库：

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

重点检查这些内容：

```shell
grep -nEi \
  'http_proxy|https_proxy|all_proxy|no_proxy|proxy|export PATH|PATH=|alias |function |MISE|NVM_DIR|PNPM_HOME|CONDA|JAVA_HOME|GOPATH|GOROOT|PYENV|RUSTUP|EDITOR|LANG|LC_|SSH_AUTH_SOCK|GPG_TTY' \
  "$HOME/.config/shell-migration/before-zsh.txt"
```

迁移规则：

- `http_proxy`、`https_proxy`、`all_proxy`、`no_proxy` 等网络代理优先通过 `~/.config/life-note/proxy.env` 加载，其他机器特有设置放到 `.zshrc` 的 `Local environment` 区域。
- 原有 `PATH` 追加项合并进 zsh 的 `path=(...)` 数组，避免重复拼接字符串。
- 原有 `alias` 和函数放到 oh-my-zsh 加载之后。
- 原有语言环境变量（如 `JAVA_HOME`、`RUSTUP_HOME`、`GOPATH`）按原值迁移；已交由 `mise` 管理的工具不要再重复初始化旧管理器。

## 8. 写入 `.zshenv` 与 `.zshrc`

### 8.1 写入轻量 `.zshenv`（保障非交互 Shell 的 PATH）

让 `ssh host 'command'` 或后台脚本等非交互 Zsh 也能直接找到 `~/.local/bin`（`mise`、`claude`、`magpie`、`mihomo`）以及 `mise` shims（`node`、`python`、`uv`、`codex`、`gh` 等），不加载任何耗时主题或插件：

```shell
touch "$HOME/.zshenv"
if ! grep -q '# >>> life-note path >>>' "$HOME/.zshenv"; then
cat >> "$HOME/.zshenv" <<'EOF_ZSHENV'

# >>> life-note path >>>
export PNPM_HOME="$HOME/.local/share/pnpm"
typeset -U path
path=(
  "$HOME/.local/bin"
  "$HOME/.local/share/mise/shims"
  "$PNPM_HOME"
  "/opt/homebrew/bin"
  "/usr/local/bin"
  "$HOME/bin"
  $path
)
export PATH
# <<< life-note path <<<
EOF_ZSHENV
fi
```

### 8.2 备份并写入 `.zshrc`

写入前先备份：

```shell
cp -a "$HOME/.zshrc" "$HOME/.zshrc.bak.$(date +%Y%m%d%H%M%S)" 2>/dev/null || true
```

写入 `~/.zshrc`（若已有自定义片段请合并而不是整文件覆盖）：

```shell
# Powerlevel10k instant prompt is disabled for stable rendering in remote terminals.

# ----- Homebrew (macOS) -----
if [[ -x /opt/homebrew/bin/brew ]]; then
  eval "$(/opt/homebrew/bin/brew shellenv)"
elif [[ -x /usr/local/bin/brew ]]; then
  eval "$(/usr/local/bin/brew shellenv)"
fi

# ----- Paths -----
export CONDA_AUTO_ACTIVATE_BASE=false
export PNPM_HOME="$HOME/.local/share/pnpm"

path=(
  "$HOME/.local/bin"
  "$PNPM_HOME"
  "/usr/local/bin"
  "$HOME/bin"
  $path
)
typeset -U path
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

# ----- mise (unified runtime & CLI manager) -----
if command -v mise &>/dev/null; then
  eval "$(mise activate zsh)"
fi

# ----- fzf (native zsh integration, fzf >= 0.48) -----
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

以下命令从本仓库根目录运行，写入配套的 Powerlevel10k 配置：

```shell
cat launch/config/p10k.zsh.part-* > "$HOME/.p10k.zsh"
chmod 0644 "$HOME/.p10k.zsh"
```

这份配置拆分保存在 `launch/config/p10k.zsh.part-*`，按文件名顺序拼接为 `~/.p10k.zsh`。配置基于 Powerlevel10k `rainbow` 模板，保留 `dir`、`vcs`、运行环境、云环境、上下文和时间等模块，并覆盖为「海上生明月」配色：

```text
mainColor    #4D5CCB
bgColor      #181F34
surfaceColor #101523
linkColor    #9ABBFE
accentColor  #E4D29A
onMainColor  #FFFFFF
textColor    #A8B3D7
```

Git 状态配色：

```text
clean      #9ABBFE
modified   #E4D29A
untracked  #7F91E8
conflicted #B66A86
```

`root@host` 使用 `#101523` 背景和 `#E4D29A` 文字，避免默认 root 红色模块过于显眼。

## 10. 安装 Nerd Font

Powerlevel10k 配套使用 `MesloLGS NF`。字体安装在显示终端的设备上；通过 SSH 使用服务器时，在发起 SSH 的本机终端设置字体。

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

VS Code 终端字体：

```json
{
  "terminal.integrated.fontFamily": "MesloLGS NF"
}
```

## 11. 验证

先检查配置语法、`mise` 激活与非交互 PATH：

```shell
zsh -n "$HOME/.zshenv"
zsh -n "$HOME/.zshrc"
zsh -n "$HOME/.p10k.zsh"

zsh -c 'command -v mise; command -v node; command -v fzf; command -v zoxide'
zsh -ic 'echo ok; mise --version; fzf --version; zoxide --version; node -v; pnpm -v'
test -r "$HOME/.p10k.zsh"
```

重新进入 zsh：

```shell
exec zsh
```

在实际交互终端中确认 Powerlevel10k 与插件已加载：

```zsh
print -r -- "$ZSH_THEME"
whence -w p10k
print -rl -- $plugins
```

前两条命令的期望输出：

```text
powerlevel10k/powerlevel10k
p10k: function
```

插件列表应包含第 5 节配置的插件。在终端中确认提示符配色、Git 状态和字体图标显示正常，自动建议、Tab 补全、语法高亮及 fzf 历史搜索（`Ctrl-R`）可用，`z` 命令可跳转已访问的目录。

## 12. 更新

`fzf`、`zoxide`、Node、pnpm、Python 等工具全部统一由 `mise` 升级：

```shell
mise self-update && mise up
```

oh-my-zsh、Powerlevel10k 与 Zsh 插件更新：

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
