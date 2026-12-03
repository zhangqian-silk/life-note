# PotPlayer 画质优化配置（LAV Filters + madVR）

PotPlayer 是一款轻量且免费的视频播放器；通过外挂 **LAV Filters** 解码器与 **madVR** 渲染器，可以显著提升本地高清与 HDR 视频的播放画质。

## 1. 安装 LAV Filters

> 发布地址：<https://github.com/Nevcairiel/LAVFilters/releases>

LAV Filters 是基于 FFmpeg 开发的开源音视频分离器与解码器，兼容性和色彩还原能力普遍优于播放器内置解码器。

- 安装完成后打开 **LAV Video Configuration**，按图调整硬解与输出格式选项：

  ![](images/2024-08-31-17-57-35.png)

## 2. 安装与配置 madVR

> 官网链接：<https://madvrenvy.com/>
>
> 下载地址：<https://www.videohelp.com/software/madVR#reviews>

madVR 是一款高精度视频渲染器，用于色彩管理、去色带与画面缩放增强。

- 解压到固定目录（**后续不要移动或删除该文件夹**），右键以**管理员身份**运行 `install.bat` 完成注册：

  ![](images/2024-08-31-17-30-35.png)

- 安装完成后，启动 `madHcCtrl.exe` 打开控制程序：

  ![](images/2024-08-31-18-17-27.png)

  - 若启动后未直接弹出设置窗口，可在任务栏右下角托盘图标中点击打开：

    ![](images/2024-08-31-18-19-03.png)

- 在对应显示设备下将色深调整为 `10 bit`（若显示器仅支持 8 bit 则保持默认）：

  ![](images/2024-08-31-18-20-19.png)

- 启用去色带（reduce banding artifacts）功能，减轻暗部色块断层：

  ![](images/2024-08-31-18-21-53.png)

- 开启平滑运动（smooth motion）或按显示器刷新率适配帧率，提升画面流畅度：

  ![](images/2024-08-31-18-22-38.png)

- 按显卡性能选择对应的缩放算法（chroma / image upscaling），避免掉帧或显卡满载过热：

  ![](images/2024-08-31-18-25-26.png)

## 3. 安装与关联 PotPlayer

> 官网链接：<https://potplayer.daum.net/>

- 从官网下载安装包执行安装，步骤中勾选**安装额外的编解码器**：

  ![](images/2024-08-31-16-31-33.png)

- 安装解码器组件界面保持勾选所有组件：

  ![](images/2024-08-31-16-35-31.png)

- 按 `F5` 打开 PotPlayer 参数选项，进入**滤镜**配置页并按下图调整基础设置：

  ![](images/2024-08-31-17-59-48.png)

- 在全局滤镜优先权中添加系统已注册的外部滤镜：

  ![](images/2024-08-31-18-48-04.png)

- 将内置源滤镜、视频解码器与音频解码器统一切换为 **LAV**（无对应选项的项保持默认即可）：
  - 修改源滤镜 / 分离器：

    ![](images/2024-08-31-18-49-29.png)

  - 修改视频解码器：

    ![](images/2024-08-31-18-50-37.png)

  - 修改音频解码器：

    ![](images/2024-08-31-18-51-36.png)

- 导入 `LAV Video Decoder` 与 `madVR`，并将优先级设为**强制使用**：

  ![](images/2024-08-31-18-33-44.png)

- 在**视频**设置中将视频渲染器切换为 `Madshi 视频渲染器`（即 madVR）：

  ![](images/2024-08-31-18-07-50.png)

- 在**声音**设置中选择对应的默认音频输出设备：

  ![](images/2024-08-31-18-06-12.png)

- 取消音频规格化（音量标准化），保留原片动态范围：

  ![](images/2024-08-31-18-46-09.png)

## 4. 进阶配置方案与参考

- 进阶画质预设方案：<https://vcb-s.com/archives/7228/comment-page-1>
- madVR 原理与调参参考：<https://blog.minz.li/CS/madVR/>
- PotPlayer + LAV + madVR 配置指南：<https://cloud.tencent.com/developer/article/2134562>
