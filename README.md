# Large Screen Control System (现场大屏播控系统)

## 1. 项目简介 (Introduction)
本项目是一个基于 Python + PyQt6 开发的双屏现场播控系统。采用“控制端(Control Panel) + 展示端(Display Window)”的双屏异显架构，专为活动现场、会议大屏等场景设计。

## 2. 核心架构 (Architecture)
*   **开发语言**: Python 3
*   **GUI 框架**: PyQt6
*   **双屏机制**: 
    *   **主屏 (Control)**: 操作员界面，负责资源管理、预监 (PVW)、播放控制。
    *   **副屏 (Display)**: 观众/大屏界面，无边框全屏显示，仅渲染最终画面 (PGM)。
*   **通信**: 信号与槽 (Signals & Slots) 实现窗口间毫秒级同步。

## 3. 功能特性 (Features)
*   **多媒体支持**:
    *   **视频**: MP4, WebM (支持播放/暂停/重播/音量控制)。
    *   **图片**: JPG, PNG (支持背景图/LOGO)。
    *   **文档**: PDF (支持翻页/跳转/缩放)。
    *   **PPT**: 支持 PPTX 幻灯片演示 (基于 pywin32 调用原生播放)。
    *   **音频**: 独立音频播放控制。
*   **专业播控**:
    *   **PVW/PGM**: 独立的预监和主输监视器。
    *   **TAKE**: 一键推送预监内容至大屏。
    *   **Blackout**: 一键黑屏/切回默认背景。
*   **资源管理**:
    *   左侧树状目录，支持按文件夹加载素材。
    *   大屏素材与音频素材分组管理。

## 4. 快速开始 (Getting Started)

### 环境要求
*   Windows 10/11
*   Python 3.10+
*   Microsoft PowerPoint (用于 PPT 播放功能)

### 安装步骤

1.  **克隆项目**
    ```bash
    git clone git@gitlab.evisioncn.com:evision-operation/large-screen-control.git
    cd large-screen-control
    ```

2.  **创建虚拟环境**
    ```bash
    python -m venv venv
    .\venv\Scripts\activate
    ```

3.  **安装依赖**
    ```bash
    pip install -r app/requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
    ```

### 启动项目
```bash
python app/main.py
```

## 5. 目录结构
```
large-screen-control/
├── app/                # 应用程序源代码
│   ├── core/           # 核心逻辑
│   ├── ui/             # 界面组件 (ControlWindow, DisplayWindow)
│   ├── utils/          # 工具类 (PPT Helper等)
│   ├── main.py         # 入口文件
│   └── requirements.txt
├── assets/             # 默认资源 (背景图等)
├── .gitignore
└── README.md
```

## 6. 打包发布 (Packaging)

若需要将项目打包为可直接分发的 `.exe` 程序，请按照以下步骤操作：

### 1. 安装打包工具
确保已激活虚拟环境，并安装 `pyinstaller` 和 `pillow`：
```bash
pip install pyinstaller pillow
```

### 2. 执行打包命令
在项目根目录下运行：
```bash
pyinstaller --noconfirm --onedir --windowed --name "亿视播控系统" --icon "assets/logo.png" --add-data "assets;assets" app/main.py
```

### 3. 获取程序
打包完成后，可以在 `dist/亿视播控系统` 目录下找到生成的可执行文件。
*   将整个 `dist/亿视播控系统` 文件夹发送给用户即可。
*   运行目录中的 `亿视播控系统.exe` 启动程序。

