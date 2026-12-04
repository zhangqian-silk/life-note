# Persona 服务部署（Hub / Node / Manager）

> **部署原则**：本指南仅负责部署 **Persona 后台常驻服务**，**全平台（含 macOS）均不安装桌面客户端应用或菜单栏 App**，日常统一通过 **Web 端**（或手机 App）访问与管理。
>
> **先确认角色再动手**：同一台设备可按需承担一种或多种角色，但**整套环境通常只需一台常开设备担任 Hub**。Agent 在执行前必须先与用户确认本机角色（`hub` / `node` / `manager` / 跳过），不得自行猜测。

---

## 1. 角色选择与平台支持

|角色|定位与职责|支持平台|底层服务形态|前置依赖|
|:---|:---|:---|:---|:---|
|**`hub`**|家庭/个人中枢：集中存储消息、设置、知识库并内置默认助手；若本机同时装有 Coding Agent，也会作为第一台执行机|Linux / macOS（**Windows 不作 Hub**）|Linux `systemd` / macOS `launchd`|Docker（或既有 PostgreSQL 16+）|
|**`node`**|算力/执行节点：在电脑上常驻 `persona-node` 与 `persona-link`，让远端 Hub 驱动本机 Coding Agent|Linux / macOS / Windows|Linux `systemd --user` / macOS `launchd` / Windows 计划任务|已有运行中的 Hub 与配对链接（Active 模式推荐）|
|**`manager`**|独立助手进程：在已有 Hub 体系下新增平等的独立助手（独立对话、记忆、收件箱、数据库），或将 Hub 内置助手拆分为独立服务|Linux / macOS|Linux `systemd --user` / macOS `launchd`|已有运行中的 Hub、一次性安装码、Docker（或 `--database-url`）|
|**`跳过`**|暂不接入 Persona|全平台|不安装|无|

- **单机常用组合**：
  - 长期开机的 Linux 主服务器：选 **`hub`**（若需把内置助手拆为独立进程，再叠加 `manager --builtin`）；
  - 日常主力 macOS 电脑、第二台 Linux 开发机或 Windows 台式机：选 **`node`**（纯后台服务接入已有 Hub，通过浏览器打开 Hub Web 端使用）；
  - 需要按业务/项目完全隔离另一套独立助手上下文与数据源时：在常开机器上额外加装 **`manager`**。

---

## 2. 角色 A：安装为 Hub（Linux / macOS）

> 若局域网或现有体系里已经有一台常开 Hub，新设备一般应直接跳到 [第 3 节（Node）](#_3-角色-b-安装为-node-纯服务、无客户端-app)，无需重复建 Hub。

### 2.1 一键安装并初始化服务

官方 Release 安装脚本会自动下载并校验 `SHA256SUMS`，随后引导执行 `personad hub setup`（初始化数据库、写入 `~/.persona/hub.json` 并注册常驻服务）：

```bash
# 完整版（默认推荐；安装过程中按需选择 /admin 访问范围，无交互默认 lan）
curl -fsSL https://github.com/nwverse/persona/releases/latest/download/install.sh | sh -s -- --hub

# 可选：显式指定 /admin 管理页访问范围（loopback / lan / cidrs / any）
# curl -fsSL https://github.com/nwverse/persona/releases/latest/download/install.sh | sh -s -- --hub --admin-access lan

# 可选：仅安装 Persona Core（不含内置功能模块，适合纯核心开发场景）
# curl -fsSL https://github.com/nwverse/persona/releases/latest/download/install.sh | sh -s -- --hub --core
```

- 安装过程中可能请求一次 `sudo` 权限以注册开机自启服务；macOS 如提示缺少数据库，先按 [Environment.md 第 4.5 节](./Environment.md#_4-5-docker-可选-与服务器-工作站持久化底座) 启动 Docker Desktop 后重跑同一命令即可（幂等安全）。
- 如需把该 Hub 的默认内置助手独立为单独服务运行，可在安装后执行：`~/.persona/bin/personad hub setup --manager-service`。

### 2.2 通过 Web 访问与配对

- 安装完成后终端会打印 **Web 端地址**（如 `http://<局域网或域名>:18660`）、**管理页地址（`/admin`）** 以及有效期 10 分钟的配对二维码 / 链接。
- 无需在本机安装任何桌面客户端，直接在浏览器打开 Web 端地址登录使用即可；配对码过期时重新生成：

```bash
~/.persona/bin/personad hub pair
```

---

## 3. 角色 B：安装为 Node（纯服务、无客户端 App）

Node 模式在本机仅安装并注册 **`persona-node`（常驻节点）** 与 **`persona-link`（连接器）** 两个后台服务，不安装 macOS 菜单栏 App 或任何桌面客户端。

### 3.1 第一步：从已有 Hub 获取配对链接（Active 模式推荐）

Active 模式由本机主动经 WSS 连接到 Hub，**可穿透 NAT，无需公网 IP、VPN 或 SSH**。二选一获取 10 分钟有效的配对链接：

- **Web 端**：打开现有 Hub 的 Web 页面 → **Machines › Add Computer** → 选择系统并输入显示名 → 复制配对链接；
- **Hub 命令行**：在 Hub 所在机器运行 `~/.persona/bin/personad hub pair --machine <设备id> --add --name "<显示名>"`。

### 3.2 Linux 与 macOS（统一 CLI 服务安装）

macOS 与 Linux 运行同一套官方脚本命令：Linux 注册 `systemd --user` 服务（`personad-node.service` + `persona-link.service`），macOS 直接注册 `launchd` 代理（`com.persona.node` + `com.persona.link`），**不依赖桌面应用**：

```bash
# Active 模式（默认推荐：本机主动连 Hub，穿透 NAT）
curl -fsSL https://github.com/nwverse/persona/releases/latest/download/install.sh | sh -s -- --node --pair '<pairing link>'

# Passive 模式（仅当本机有固定可达地址、希望由 Hub 主动连入时使用）
# curl -fsSL https://github.com/nwverse/persona/releases/latest/download/install.sh | sh -s -- --node --listen :18663
```

- 若本机仅作为执行机使用其他引擎（如 Orca），不需要安装 `herdr`，可在管道右侧追加 `PERSONA_SKIP_HERDR=1`。
- 配对连接建立后，在 Persona Web 端（或手机 App）弹出的设备确认提示中点击 **This is my computer（这是我的电脑）**，否则设备不会被信任且 24 小时后自动移除。

### 3.3 Windows（PowerShell 纯后台计划任务，仅支持 Node）

Windows 不支持作为 Hub，但可作为 Node 后台服务接入已有 Hub。官方发布页提供单文件 `.exe.gz` 与 `SHA256SUMS`，在 PowerShell 中下载校验并注册登录自启计划任务（无需管理员权限，也不需要桌面客户端）：

```powershell
$arch = if ($env:PROCESSOR_ARCHITECTURE -eq 'ARM64') { 'arm64' } else { 'amd64' }
$base = 'https://github.com/nwverse/persona/releases/latest/download'
$dir = Join-Path $env:USERPROFILE '.persona\downloads'
New-Item -ItemType Directory -Force $dir | Out-Null
curl.exe -fL "$base/SHA256SUMS" -o "$dir\SHA256SUMS"

foreach ($bin in @("persona-link-windows-$arch.exe", "personad-windows-$arch.exe")) {
  curl.exe -fL "$base/$bin.gz" -o "$dir\$bin.gz"
  $match = Select-String -LiteralPath "$dir\SHA256SUMS" -Pattern " $([regex]::Escape($bin)).gz$"
  $expected = $match.Line.Split()[0]
  $actual = (Get-FileHash -LiteralPath "$dir\$bin.gz" -Algorithm SHA256).Hash.ToLowerInvariant()
  if (-not $expected -or $actual -ne $expected) { throw "SHA-256 mismatch: $bin" }

  $in = [IO.File]::OpenRead("$dir\$bin.gz")
  try {
    $gz = [IO.Compression.GzipStream]::new($in, [IO.Compression.CompressionMode]::Decompress)
    try {
      $out = [IO.File]::Create("$dir\$bin")
      try { $gz.CopyTo($out) } finally { $out.Dispose() }
    } finally { $gz.Dispose() }
  } finally { $in.Dispose() }
}

# 注册 Persona Link + Resident Node 计划任务并配对（不需要本机跑 Agent 时可改用 --no-node）
& "$dir\persona-link-windows-$arch.exe" install --personad "$dir\personad-windows-$arch.exe" --pair '<pairing link>'
& "$env:USERPROFILE\.persona\bin\persona-link.exe" status
```

配对后同样需在 Persona Web 端确认 **This is my computer（这是我的电脑）**。

---

## 4. 角色 C：安装为 Manager（独立助手服务，Linux / macOS）

当需要在已有 Hub 下运行额外独立助手（或把默认内置助手拆为独立进程）时，按以下步骤部署：

### 4.1 准备 `personad` 二进制

若本机尚未安装 `~/.persona/bin/personad`（未装过 Hub），先拉取二进制程序：

```bash
curl -fsSL https://github.com/nwverse/persona/releases/latest/download/install.sh | PERSONA_SKIP_HERDR=1 sh
```

### 4.2 加入 Hub 并注册为常驻服务

- **场景 1 · 新增独立助手**：先在 Persona Web 端新建助手获取一次性 `<install code>`，再在本机执行（默认自动通过 Docker 起独立 Postgres 容器；如需复用外部 Postgres 则追加 `--database-url "<postgres_url>"`）：

```bash
~/.persona/bin/personad manager join "<hub地址>" "<install_code>" --install
```

- **场景 2 · 将 Hub 的默认内置助手独立为单独服务**：先在 Hub 上执行 `~/.persona/bin/personad hub manager-code` 生成一次性绑定码，再通过环境变量注入（避免明文码进进程参数）：

```bash
printf '请输入内置 Manager 绑定码（输入时不回显）: '
stty -echo; IFS= read -r PERSONA_MANAGER_CODE; stty echo; printf '\n'
export PERSONA_MANAGER_CODE
~/.persona/bin/personad manager join --builtin "<hub地址>" --install
unset PERSONA_MANAGER_CODE
```

---

## 5. 验收、日常升级与凭据安全

### 5.1 按角色验收命令

```bash
# 通用版本核验
~/.persona/bin/personad version

# Hub 角色：检查配置、网络、证书与健康接口
~/.persona/bin/personad hub doctor

# Node 角色：检查连接器状态与本机节点自检（Windows 将路径替换为 %USERPROFILE%\.persona\bin\persona-link.exe）
~/.persona/bin/persona-link status
~/.persona/bin/personad node doctor

# Manager 角色：检查独立助手服务与数据库状态
~/.persona/bin/personad manager status
```

同时可运行 `python3 launch/tools/envctl.py status`，在持久化状态栏确认 `Persona角色` 与 `personad` 版本观测一致。

### 5.2 日常升级

- **Hub**：重跑 `install.sh --hub` 下载新版并热切换（`personad hub switch` 支持边缘代理无重启切换）。
- **Node**：支持由已连接的 Hub 远端推送更新，也可在本机复跑 `install.sh --node` 或在 Windows 重新下载校验官方 Release。
- **Manager**：更新 `personad` 后使用 `personad manager status` 核验服务运行状态。

### 5.3 凭据与隐私边界

- `~/.persona/hub.json`、`~/.persona/link.json`、`~/.persona/managers/*/manager.json` 均包含服务令牌，权限须保持 `600`，**严禁**纳入公开仓库、跨机 `file_transfer` 同步或贴入交接报告。
- Linux 服务器部署后务必确认已按 [Environment.md 第 4.5 节](./Environment.md#_4-5-docker-可选-与服务器-工作站持久化底座) 开启 `sudo loginctl enable-linger "$USER"`，避免退出 SSH 后 `systemd --user` 回收 Persona 后台服务。
