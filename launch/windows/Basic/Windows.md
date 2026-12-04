# Windows 基础环境配置

记录 Windows 客户端的必备基础工具（Visual Studio Code 默认文本编辑器、Git、Git LFS、GitHub CLI `gh`、QQ / 微信 / Steam）以及常见开发工具（JDK、Make、Neo4j）的安装方法与环境变量配置图解。如需将本机接入 Persona（仅作为 Node 后台计划任务，不装桌面客户端），另见 [Persona 服务部署](../../Persona.md)。

> **快捷提示**：Windows 10/11 已内置 `winget`，若无需自定义安装目录，可直接通过 `winget` 一键安装并自动配置 `PATH`；需要指定版本或手工排查环境变量时，按下方图文步骤操作即可。

## 1. Visual Studio Code（设为默认文本编辑器）

### 1.1 官方渠道安装

优先使用 `winget` 安装（自动配置 `code` 命令行入口到 `PATH`；日常通过 VS Code 应用内自更新或 `winget upgrade -e --id Microsoft.VisualStudioCode` 升级）：

```powershell
winget install -e --id Microsoft.VisualStudioCode
```

> 若改用 [Visual Studio Code 官网](https://code.visualstudio.com/) 图形安装器，安装向导中务必勾选 **“添加到 PATH”** 与 **“将 Code 注册为受支持的文件类型的编辑器”**。

### 1.2 设为默认文本编辑器

完成以下三步，使 Git、PowerShell 与 Windows 资源管理器统一使用 VS Code 打开纯文本与代码文件：

1. **配置 Git 默认编辑器**（重开终端使 `code` 生效后执行）：

```powershell
git config --global core.editor "code --wait"
```

2. **配置 PowerShell 默认编辑器环境变量**（幂等写入 `$PROFILE`）：

```powershell
if (!(Test-Path -Path $PROFILE)) {
  New-Item -ItemType File -Path $PROFILE -Force | Out-Null
}
if (-not (Select-String -Path $PROFILE -Pattern '# >>> silk-hub editor >>>' -Quiet)) {
  Add-Content -Path $PROFILE -Value @'

# >>> silk-hub editor >>>
$env:EDITOR = "code --wait"
$env:VISUAL = "code --wait"
# <<< silk-hub editor <<<
'@
}
```

3. **配置 Windows 系统默认应用**（受 Windows 10/11 文件关联保护限制，需人工在系统设置中确认）：
   - 打开 **设置 › 应用 › 默认应用**，搜索并进入 **Visual Studio Code**，将 `.txt`、`.md`、`.json`、`.yaml`、`.yml`、`.toml`、`.ini`、`.log` 等常见纯文本与代码后缀的默认打开方式设为 **Visual Studio Code**；
   - 或在资源管理器中右键目标文件 → **打开方式 › 选择其他应用 › Visual Studio Code › 始终**。

### 1.3 验收

```powershell
code --version
git config --global --get core.editor
```

---

## 2. Git、Git LFS 与 GitHub CLI（`gh`）

Windows 客户端链路同样需要安装并初始化 **Git LFS** 与 **GitHub CLI（`gh`）**，避免拉取大文件仓库时只检出指针文本，并统一通过 `gh` 管理 Issue / PR 与 Git 凭据。

### 2.1 官方渠道安装与初始化

```powershell
# 安装 Git for Windows（内置 Git LFS）与 GitHub CLI（gh）
winget install -e --id Git.Git
winget install -e --id GitHub.cli

# 如本机已有 Git 但缺少或需单独升级 Git LFS，可补装独立包：
# winget install -e --id GitHub.GitLFS

# 重开终端后，为当前用户注册全局 Git LFS 钩子（必做）
git lfs install
```

### 2.2 GitHub CLI（`gh`）授权与 Git 凭据关联（可选，需人工交互）

```powershell
# 启动浏览器 OAuth 登录（桌面端默认走 HTTPS；如已配置本机 SSH 密钥可将 -p https 改为 -p ssh）
gh auth status
if ($LASTEXITCODE -ne 0) {
  gh auth login -h github.com -p https --web
}

# 将 gh 注册为 Git 凭据助手，推拉私有仓库免反复输入凭据
gh auth setup-git
```

### 2.3 验收

```powershell
git --version
git lfs version
git config --global --get filter.lfs.process
gh --version
gh auth status
```

确认 `filter.lfs.process` 输出 `git-lfs filter-process` 且 `gh --version` 正常返回（已完成登录时 `gh auth status` 与 `gh api user -q .login` 均应通过）。

---

## 3. 桌面常用应用（QQ、微信、Steam）

Windows 客户端统一通过 `winget` 安装最新版官方包（`envctl.py install` 会自动调度以下三条命令；日常均支持应用内自更新或 `winget upgrade`）：

```powershell
# QQ（NT 架构官方最新版）
winget install -e --id Tencent.QQ.NT

# 微信（4.x 跨平台官方最新版）
winget install -e --id Tencent.WeChat.Universal

# Steam（启动后自动更新）
winget install -e --id Valve.Steam
```

- **人工断点**：三款应用安装后首次启动需人工扫码登录（Steam 另需 Steam Guard 校验）。
- **Google 生态 CLI（可选）**：如需使用 GCP（`gcloud`）或 Google 云盘（`gwscli` / `rclone`），直接执行 `python launch/tools/envctl.py install --only gcloud,gwscli,rclone` 按官方渠道安装（官方 `google-colab-cli` 暂不支持原生 Windows，可在 WSL 2 中使用，详见 [Environment.md 第 4.7 节](../../Environment.md#_4-7-google-生态-cli-gcp-colab-google-云盘-可选)）。

---

## 4. JDK

### 4.1 版本与概念速记

- **开发直接装 JDK**：JDK（Java Development Kit）已内置运行环境（JRE）与虚拟机（JVM）；JDK 11 及以上版本不再单独分发 JRE。
- **版本选择**：一般开发优先选择长期支持版（LTS，如 JDK 17 / JDK 21），也可使用开源发行版 Eclipse Temurin。

### 4.2 快捷安装（winget，可选）

```powershell
winget install --id EclipseAdoptium.Temurin.21.JDK -e
```

### 4.3 手动安装与环境变量配置

1. 前往 [Oracle Java Archive](https://www.oracle.com/cn/java/technologies/downloads/archive/) 下载对应版本安装器：

   ![](images/2024-01-27-20-02-31.png)

2. 运行安装器完成安装：

   ![](images/2024-01-27-20-34-09.png)

3. 配置系统环境变量：
   - 新增 `JAVA_HOME` 变量，指向 JDK 安装根目录：

     ![](images/2024-01-27-20-36-17.png)

   - 编辑 `Path`：
     - 高版本（如 JDK 17+）只需添加 `%JAVA_HOME%\bin`；低版本（如 JDK 8）若包含独立 `jre` 目录，可按需补充 `%JAVA_HOME%\jre\bin`。
     - 若系统已有自动注入的旧路径（如 `C:\Program Files (x86)\Common Files\Oracle\Java\javapath`），建议删除以避免覆盖 `JAVA_HOME` 指向的版本。

     ![](images/2024-01-27-20-40-18.png)

4. 重开终端验证 `java -version` 与 `javac -version`：

   ![](images/2024-01-27-20-46-56.png)

---

## 5. Make

### 5.1 快捷安装（winget，可选）

```powershell
winget install --id GnuWin32.Make -e
```

### 5.2 手动安装与环境变量配置

1. 前往 [GnuWin32 Make 官网](https://gnuwin32.sourceforge.net/packages/make.htm) 下载安装器：

   ![](images/2024-01-21-22-35-47.png)

2. 运行安装器完成安装：

   ![](images/2024-01-21-22-38-21.png)

3. 将安装目录下的 `bin` 路径加入系统 `Path`：

   ![](images/2024-01-21-22-45-27.png)

4. 重开终端执行 `make -v` 验证：

   ![](images/2024-01-21-22-46-52.png)

---

## 6. Neo4j

1. 先按上文完成 JDK 安装，并确认与 Neo4j 所需 Java 版本匹配，参见 [Neo4j Java 版本要求](https://neo4j.com/docs/operations-manual/5/installation/requirements/#deployment-requirements-java)：

   ![](images/2024-01-27-22-34-59.png)

2. 前往 [Neo4j Deployment Center](https://neo4j.com/deployment-center/#gdb-tab) 下载社区版（Community Edition）压缩包：

   ![](images/2024-01-27-21-15-16.png)

3. 将下载得到的 `.zip` 直接解压；因运行时需要写入数据与日志，推荐解压到**非系统盘**无中文空格路径。

4. 配置系统环境变量：
   - 新增 `NEO4J_HOME` 变量，指向解压后的根目录：

     ![](images/2024-01-27-22-31-04.png)

   - 在 `Path` 中添加 `%NEO4J_HOME%\bin`：

     ![](images/2024-01-27-22-21-39.png)

5. 重开终端执行 `neo4j.bat console` 启动服务：

   ![](images/2024-01-27-22-33-00.png)

6. 浏览器访问启动日志提示的控制台地址 `http://localhost:7474`：

   ![](images/2024-01-28-19-52-27.png)

7. 使用默认初始账号密码登录（用户名与密码均为 `neo4j`），首次登录后按提示修改密码。
