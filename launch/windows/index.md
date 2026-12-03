# Windows 专区

本目录集中保存 Windows 原生系统与软件配置，截图随各篇文档一同维护；`launch/` 默认的主配置流程面向 Linux / macOS。

- [Windows 基础环境](./Basic/Windows.md)：Visual Studio Code（默认文本编辑器）、Git 与 Git LFS，以及 JDK、Make、Neo4j 的 `winget` 快捷安装与手工环境变量配置图解。
- [PotPlayer](./program/PotPlayer.md)：LAV Filters 解码器、madVR 渲染器与 PotPlayer 播放画质配置图解。

如果使用 WSL 2，可在 Linux 子系统内直接执行 [持久化环境配置（Agent 手册）](../Environment.md) 中对应发行版的步骤；Windows 宿主软件仍参考本专区。两个环境的 `HOME`、`PATH` 和安装目录相互独立管理。
