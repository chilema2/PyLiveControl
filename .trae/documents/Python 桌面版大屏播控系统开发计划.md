我们将基于 `PyQt6` 框架开发一个全新的桌面应用程序，完整复刻 `DESIGN.md` 的功能，并利用 Python 的系统级能力增强对 PPT 的支持。

### 1. 项目结构初始化
在 `e:\vs_project\large-screen-control` 下创建 `python_app` 目录：
- `main.py`: 程序入口，负责多屏检测与窗口启动。
- `requirements.txt`: 依赖库清单。
- `ui/`: 界面模块（控制端窗口、展示端窗口）。
- `core/`: 核心逻辑（资源管理、播放控制、信号通信）。
- `utils/`: 工具类（PPT 自动化控制、PDF 渲染器）。

### 2. 技术栈选型
- **GUI 框架**: `PyQt6` (支持现代化暗色主题 `pyqt6-dark-theme`)。
- **视频播放**: `PyQt6.QtMultimedia` (原生支持 MP4，无需额外安装播放器)。
- **PDF 引擎**: `PyMuPDF` (fitz) (高性能渲染 PDF 为图片)。
- **PPT 引擎**: `pywin32` (通过 COM 接口直接遥控 PowerPoint/WPS，支持动画)。

### 3. 核心功能实现规划
#### Phase 1: 基础架构与多屏管理
- 实现 `App` 类，启动时自动检测显示器数量。
- 创建 **控制端 (ControlWindow)**：运行在主屏。
- 创建 **展示端 (DisplayWindow)**：自动定位到副屏并全屏（无边框）。
- 建立信号槽 (Signal/Slot) 通信机制，实现控制端对展示端的毫秒级控制。

#### Phase 2: 资源管理与预览 (Control Panel)
- **UI 布局**: 左侧资源库、中间 PVW/PGM 双监视器、右侧属性控制。
- **资源加载**: 支持拖拽或点击上传 MP4, PDF, PPT。
- **预监 (PVW)**: 点击资源列表，在控制端左屏预览（视频自动静音播放，文档显示第一页）。

#### Phase 3: 播控逻辑 (Take & Playback)
- **TAKE 推送**: 点击 TAKE 按钮，将 PVW 内容同步到 PGM 和副屏。
- **视频控制**: 播放/暂停、进度条拖拽、音量控制、循环播放。
- **文档控制**: 上一页/下一页、页码跳转。
- **黑屏 (Blackout)**: 一键黑屏/恢复。

#### Phase 4: 原生 PPT 支持 (Python 独有优势)
- 使用 `win32com` 封装 PowerPoint 控制类。
- 实现：打开 PPT -> 设置并在副屏全屏放映 -> 控制端发送翻页指令。
- *注：此功能依赖系统已安装 Office PowerPoint 或 WPS。*

### 4. 依赖安装
将创建 `requirements.txt` 包含：
- `PyQt6`
- `PyMuPDF`
- `pywin32`
- `qdarktheme` (可选，用于快速实现暗色模式)
