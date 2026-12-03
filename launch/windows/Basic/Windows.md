# Windows 基础环境配置

记录 Windows 下常见基础开发工具（JDK、Make、Neo4j）的安装方法与环境变量配置图解。

> **快捷提示**：Windows 10/11 已内置 `winget`，若无需自定义安装目录，可直接通过 `winget` 一键安装并自动配置 `PATH`；需要指定版本或手工排查环境变量时，按下方图文步骤操作即可。

## 1. JDK

### 1.1 版本与概念速记

- **开发直接装 JDK**：JDK（Java Development Kit）已内置运行环境（JRE）与虚拟机（JVM）；JDK 11 及以上版本不再单独分发 JRE。
- **版本选择**：一般开发优先选择长期支持版（LTS，如 JDK 17 / JDK 21），也可使用开源发行版 Eclipse Temurin。

### 1.2 快捷安装（winget，可选）

```powershell
winget install --id EclipseAdoptium.Temurin.21.JDK -e
```

### 1.3 手动安装与环境变量配置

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

## 2. Make

### 2.1 快捷安装（winget，可选）

```powershell
winget install --id GnuWin32.Make -e
```

### 2.2 手动安装与环境变量配置

1. 前往 [GnuWin32 Make 官网](https://gnuwin32.sourceforge.net/packages/make.htm) 下载安装器：

   ![](images/2024-01-21-22-35-47.png)

2. 运行安装器完成安装：

   ![](images/2024-01-21-22-38-21.png)

3. 将安装目录下的 `bin` 路径加入系统 `Path`：

   ![](images/2024-01-21-22-45-27.png)

4. 重开终端执行 `make -v` 验证：

   ![](images/2024-01-21-22-46-52.png)

---

## 3. Neo4j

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
