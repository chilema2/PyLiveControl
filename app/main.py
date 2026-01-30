import sys
import os
from PyQt6.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QLabel
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QScreen, QIcon
from ui.control_window import ControlPanel
from ui.display_window import DisplayWindow
from utils.ppt_helper import ppt_controller

class ControlWindow(QMainWindow):
    def __init__(self, display_window: DisplayWindow):
        super().__init__()
        self.display_window = display_window
        self.setWindowTitle("亿视播控-控制端")
        self.resize(1280, 720)
        
        # 加载控制面板 UI
        self.panel = ControlPanel()
        self.setCentralWidget(self.panel)
        
        # 连接信号
        self.panel.sig_take.connect(self.on_take)
        
        # 连接 PDF 控制信号
        self.panel.sig_pdf_prev.connect(self.display_window.prev_pdf_page)
        self.panel.sig_pdf_next.connect(self.display_window.next_pdf_page)
        self.panel.sig_pdf_goto.connect(self.display_window.goto_pdf_page)
        
        # 连接 PPT 控制信号
        self.panel.sig_ppt_prev.connect(self.display_window.prev_ppt_slide)
        self.panel.sig_ppt_next.connect(self.display_window.next_ppt_slide)
        
        # 连接黑屏/背景信号
        self.panel.sig_black_screen.connect(self.display_window.stop_all)
        
        # 连接视频控制信号
        self.panel.sig_video_play.connect(self.display_window.toggle_video)
        self.panel.sig_video_replay.connect(self.display_window.replay_video)
        self.panel.sig_video_vol.connect(self.display_window.set_volume)
        self.panel.sig_video_seek.connect(self.display_window.seek_video) # 连接跳转信号
        
        # Connect Display Window signals
        self.display_window.sig_media_finished.connect(self.panel.on_media_finished)
        
        # 自动检测屏幕
        self.detect_screens()
        
    def on_take(self, path, res_type):
        print(f"TAKE: {path} ({res_type})")
        
        # 检查副屏状态，如果未显示则启动
        if not self.display_window.isVisible():
            print("Display window is not visible. Relaunching...")
            self.launch_display_window()
            
        if res_type == 'video':
            self.display_window.play_video(path)
        elif res_type == 'pdf':
            self.display_window.show_pdf(path)
        elif res_type == 'image':
            self.display_window.show_image(path)
        elif res_type == 'ppt':
            # 停止其他层
            self.display_window.stop_all()
            # 启动 PPT
            ppt_controller.open_presentation(path)
            ppt_controller.play_on_screen()
        elif res_type == 'web':
            self.display_window.show_web(path)
        
    def detect_screens(self):
        screens = QApplication.screens()
        print(f"Detected {len(screens)} screens")
        for i, screen in enumerate(screens):
            print(f"Screen {i}: {screen.name()} {screen.geometry()}")
            
        # 如果有副屏，自动将展示端发射过去
        if len(screens) > 1:
            self.launch_display_window()
        else:
            print("Single screen mode. Display window will open normally.")
            self.display_window.show()

    def launch_display_window(self):
        """启动/激活展示端窗口并移动到副屏"""
        screens = QApplication.screens()
        if len(screens) > 1:
            # 默认最后一个屏幕为副屏
            target_screen = screens[-1]
            print(f"Launching Display on Screen: {target_screen.name()}")
            self.display_window.enter_fullscreen_on_screen(target_screen)
        else:
            self.display_window.show()

def get_resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        # base_path = os.path.abspath(".")
        # 兼容开发环境：main.py 在 app/ 目录下，资源在 assets/ (上级目录)
        base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    return os.path.join(base_path, relative_path)

def main():
    # Windows 任务栏图标修复
    import ctypes
    if os.name == 'nt':
        myappid = 'evision.large_screen_control.version.1.0' 
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)

    app = QApplication(sys.argv)
    app.setApplicationName("亿视播控系统")
    
    # 设置应用图标
    logo_path = get_resource_path(os.path.join("assets", "logo.png"))
    if os.path.exists(logo_path):
        app.setWindowIcon(QIcon(logo_path))
    
    # 应用暗色主题
    import qdarktheme
    try:
        qdarktheme.setup_theme()
    except AttributeError:
        app.setStyleSheet(qdarktheme.load_stylesheet())
    
    display_win = DisplayWindow()
    
    # 尝试加载默认背景图片
    bg_candidates = [
        get_resource_path(os.path.join("assets", "background.jpg")),
        get_resource_path(os.path.join("assets", "background.png")),
        get_resource_path(os.path.join("assets", "background.jpeg")),
    ]
    
    from core.app_state import app_state
    
    bg_found = False
    for bg_path in bg_candidates:
        if os.path.exists(bg_path):
            print(f"Loading background image: {os.path.abspath(bg_path)}")
            abs_path = os.path.abspath(bg_path)
            display_win.set_background_image(abs_path)
            app_state.default_background_path = abs_path
            bg_found = True
            break
            
    if not bg_found:
        print("No background image found in assets folder.")
            
    control_win = ControlWindow(display_win)
    control_win.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
