# Windows 专区

本目录集中保存 Windows 专属图形化软件与系统设置图解；常规开发工具的跨平台自动检测、安装与升级已统一纳入 [持久化环境配置（三端统一）](../Environment.md) 的 `launch/tools/envctl.py`。

- [Windows 基础环境](./Basic/Windows.md)：Visual Studio Code（默认文本编辑器）、Git、Git LFS、GitHub CLI（`gh`）、QQ / 微信 / Steam，以及 JDK、Make、Neo4j 的 `winget` 快捷安装与手工环境变量配置图解。
- [Persona 服务部署（Node 后台计划任务）](../Persona.md)：Windows 仅作为 Persona Node 后台服务接入已有 Hub，不安装桌面客户端，统一通过 Web 访问。
- [PotPlayer](./program/PotPlayer.md)：LAV Filters 解码器、madVR 渲染器与 PotPlayer 播放画质配置图解。

如果使用 WSL 2，可在 Linux 子系统内直接运行 `envctl.py` 并按 [持久化环境配置（三端统一）](../Environment.md) 推进；Windows 宿主软件仍参考本专区。两个环境的 `HOME`、`PATH` 和安装目录相互独立管理。
