# Silk Hub

旅行、生活、开发环境与兴趣学习的个人知识库。内容使用 Markdown 编写，通过 VitePress 生成静态网站，并由 GitHub Actions 自动发布到 GitHub Pages。

站点地址：<https://zhangqian-silk.github.io/silk-hub/>

## 发给 Persona / Agent 初始化新设备

直接把本仓库地址发给你的 **Persona 助手**，即可触发端到端引导流程：

1. Persona 阅读 [新机冷启动](launch/Bootstrap.md) 顶部的「总控接管协议」，主动给你生成当前 Hub 的新设备配对命令与极简引导 Agent 安装步骤（先 5 秒探测 GitHub / Google / OpenAI / Anthropic 连通性，能直连则跳过代理）。
2. 新设备接入 Persona 后，由 Persona 通过 `file_transfer` 同步非敏感配置模板，再调用 `task_plan` 远程操控新设备按 [持久化环境配置手册](launch/Environment.md) 自动完成安装与验收。

## 内容导航

- `travel/`：城市景点、餐厅、路线和旅行贴士。
- `launch/`：跨平台开发环境配置体系，包含 [新机冷启动](launch/Bootstrap.md)、[持久化环境配置（三端统一）](launch/Environment.md)（由零依赖跨平台脚本 `launch/tools/envctl.py` 与声明式清单 `launch/config/tools.json` 统一驱动 macOS / Linux / Windows 工具与 Skills 观测/同步），以及 [Persona 服务部署](launch/Persona.md)、[AI CLI 与 Magpie 网关](launch/AI-CLI.md)、[Agent Skills 与工程规范](launch/Skills.md)、[Zsh 与终端外观](launch/Zsh.md)、[按需代理](launch/Proxy.md) 专项分册。
- `launch/windows/`：[Windows 专区](launch/windows/index.md)，集中保存 Windows 基础环境与 PotPlayer 等软件配置。
- `daily/`：营养与日常生活笔记。
- `games/`：游戏娱乐笔记，包含日麻牌效三篇体系指南（`games/mahjong/`）以及 Steam 市场工具（`games/steam.md`）。
- `web.md`：实用网站收藏。

## 本地开发

需要 Node.js 20 或更高版本。

```shell
npm ci
npm run docs:dev
```

常用命令：

```shell
npm run docs:dev      # 启动开发服务器
npm run docs:build    # 生成生产站点
npm run docs:preview  # 预览生产构建
npm run check         # 检查内容资源并执行生产构建
```

构建结果位于 `.vitepress/dist/`。

## 添加内容

1. 将 Markdown 文档放入对应分类目录。
2. 图片放入文档同级的 `images/` 目录，并使用相对路径引用。
3. 在 `.vitepress/config.mts` 中补充导航或侧边栏入口。
4. 提交前运行 `npm run check`，确认图片引用和生产构建正常。

仓库中的 `agent.md` 记录了 Markdown 格式约定。

## GitHub Pages 部署

`.github/workflows/deploy-pages.yml` 会在内容推送到 `master` 后自动构建和发布站点。

首次使用时，需要在 GitHub 仓库中打开：

```text
Settings → Pages → Build and deployment → Source → GitHub Actions
```

此后每次推送到 `master` 都会触发新版本部署，也可以在 Actions 页面手动运行工作流。

## License

[MIT](LICENSE)
