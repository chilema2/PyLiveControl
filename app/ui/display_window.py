from PyQt6.QtWidgets import QMainWindow, QWidget, QVBoxLayout, QLabel, QSizePolicy
from PyQt6.QtCore import Qt, QUrl, pyqtSignal
from PyQt6.QtGui import QScreen, QPixmap, QImage, QColor
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
from PyQt6.QtMultimediaWidgets import QVideoWidget
from PyQt6.QtWebEngineWidgets import QWebEngineView
import fitz  # PyMuPDF
import os
from utils.ppt_helper import ppt_controller

class DisplayWindow(QMainWindow):
    sig_media_finished = pyqtSignal() # 视频播放结束信号

    def __init__(self):
        super().__init__()
        self.setWindowTitle("亿视播控-显示端")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setStyleSheet("background-color: black;")
        
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.layout = QVBoxLayout(self.central_widget)
        self.layout.setContentsMargins(0, 0, 0, 0)
        
        # 1. 默认画面 (背景/黑屏)
        self.label_default = QLabel("WAITING FOR SIGNAL")
        self.label_default.setStyleSheet("color: white; font-size: 40px; font-weight: bold;")
        self.label_default.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label_default.setScaledContents(True) # 允许自动缩放内容铺满
        self.label_default.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.layout.addWidget(self.label_default)
        
        # 背景图片存储
        self.background_pixmap = None
        
        # 2. 视频播放器
        self.video_widget = QVideoWidget()
        self.video_widget.setAspectRatioMode(Qt.AspectRatioMode.IgnoreAspectRatio)
        self.video_widget.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.video_widget.hide()
        self.layout.addWidget(self.video_widget)
        
        self.player = QMediaPlayer()
        self.audio_output = QAudioOutput()
        self.player.setAudioOutput(self.audio_output)
        self.player.setVideoOutput(self.video_widget)
        # 连接状态变化信号，处理视频播放结束
        self.player.mediaStatusChanged.connect(self.on_media_status_changed)
        
        # 3. 图片/PDF 渲染层
        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.image_label.hide()
        self.layout.addWidget(self.image_label)
        
        # 4. 网页浏览器
        self.web_view = QWebEngineView()
        self.web_view.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.web_view.page().setBackgroundColor(QColor("black"))
        self.web_view.hide()
        self.layout.addWidget(self.web_view)
        
        # 状态
        self.current_pdf_doc = None
        self.current_pdf_page = 0

    def enter_fullscreen_on_screen(self, screen: QScreen):
        self.setScreen(screen)
        self.move(screen.geometry().x(), screen.geometry().y())
        self.showFullScreen()
        self.raise_()

    def on_media_status_changed(self, status):
        """当视频播放结束时，显示默认背景"""
        if status == QMediaPlayer.MediaStatus.EndOfMedia:
            self.show_default_screen()
            self.sig_media_finished.emit()

    def play_video(self, path):
        # 隐藏其他层
        self.label_default.hide()
        self.image_label.hide()
        self.web_view.hide()
        self.web_view.setUrl(QUrl("about:blank")) # 确保切换到视频时清除网页
        self.video_widget.show()
        
        self.player.setSource(QUrl.fromLocalFile(path))
        # 仅暂停在第一帧，不自动播放
        self.player.play()
        self.player.pause()
        self.player.setPosition(0)

    def toggle_video(self):
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
        else:
            self.player.play()

    def set_volume(self, value):
        # value is 0-100
        self.audio_output.setVolume(value / 100.0)

    def seek_video(self, position):
        """跳转视频进度"""
        if self.player.mediaStatus() in [
            QMediaPlayer.MediaStatus.BufferedMedia, 
            QMediaPlayer.MediaStatus.LoadedMedia,
            QMediaPlayer.MediaStatus.BufferingMedia
        ]:
            self.player.setPosition(position)
            
    def replay_video(self):
        self.player.setPosition(0)
        self.player.play()
        # 确保显示视频层（防止之前已经结束后切回了背景）
        self.label_default.hide()
        self.image_label.hide()
        self.web_view.hide()
        self.video_widget.show()
        
    def show_pdf(self, path, page_index=0):
        # 隐藏其他层
        self.label_default.hide()
        self.video_widget.hide()
        self.web_view.hide()
        self.web_view.setUrl(QUrl("about:blank")) # 确保切换到图片/PDF时清除网页
        self.player.stop()
        self.image_label.show()
        
        try:
            if not self.current_pdf_doc or self.current_pdf_doc.name != path:
                self.current_pdf_doc = fitz.open(path)
                
            self.current_pdf_page = page_index
            self.render_pdf_page(page_index)
        except Exception as e:
            print(f"PDF Error: {e}")

    def show_image(self, path):
        """显示图片"""
        # 隐藏其他层
        self.label_default.hide()
        self.video_widget.hide()
        self.web_view.hide()
        self.web_view.setUrl(QUrl("about:blank")) # 确保切换到图片/PDF时清除网页
        self.player.stop()
        self.image_label.show()
        
        try:
            pixmap = QPixmap(path)
            self.image_label.setPixmap(pixmap.scaled(
                self.size(),
                Qt.AspectRatioMode.IgnoreAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            ))
            # 清除 PDF 状态，防止混淆
            self.current_pdf_doc = None
        except Exception as e:
            print(f"Image Error: {e}")

    def show_web(self, url):
        """显示网页"""
        # 隐藏其他层
        self.label_default.hide()
        self.video_widget.hide()
        self.image_label.hide()
        self.player.stop()
        self.web_view.show()
        
        if self.web_view.url() != QUrl(url):
            self.web_view.load(QUrl(url))
        self.current_pdf_doc = None
            
    def render_pdf_page(self, page_index):
        if not self.current_pdf_doc: return
        
        # 边界检查
        if page_index < 0: page_index = 0
        if page_index >= len(self.current_pdf_doc): page_index = len(self.current_pdf_doc) - 1
        
        self.current_pdf_page = page_index
        
        page = self.current_pdf_doc.load_page(page_index)
        pix = page.get_pixmap(matrix=fitz.Matrix(2, 2)) # 2x 缩放以清晰显示
        
        img_format = QImage.Format.Format_RGB888
        img = QImage(pix.samples, pix.width, pix.height, pix.stride, img_format)
        
        # 适应屏幕大小
        pixmap = QPixmap.fromImage(img)
        self.image_label.setPixmap(pixmap.scaled(
            self.size(), 
            Qt.AspectRatioMode.KeepAspectRatio, 
            Qt.TransformationMode.SmoothTransformation
        ))
        
    def next_pdf_page(self):
        if self.current_pdf_doc:
            self.render_pdf_page(self.current_pdf_page + 1)
            
    def prev_pdf_page(self):
        if self.current_pdf_doc:
            self.render_pdf_page(self.current_pdf_page - 1)
            
    def goto_pdf_page(self, page_num):
        # page_num is 1-based index
        if self.current_pdf_doc:
            self.render_pdf_page(page_num - 1)

    def next_ppt_slide(self):
        ppt_controller.next_slide()

    def prev_ppt_slide(self):
        ppt_controller.prev_slide()

    def set_background_image(self, path):
        """设置默认背景图片"""
        if path and os.path.exists(path):
            self.background_pixmap = QPixmap(path)
            self.show_default_screen()
        else:
            self.background_pixmap = None
            self.label_default.setText("WAITING FOR SIGNAL")
            self.label_default.setPixmap(QPixmap()) # Clear

    def show_default_screen(self):
        """显示默认画面（背景图或文字）"""
        self.player.stop()
        self.video_widget.hide()
        self.image_label.hide()
        self.label_default.show()
        
        if self.background_pixmap:
            # 直接设置原始 Pixmap，配合 setScaledContents(True) 自动铺满
            # 避免重复调用 scaled 导致可能的性能问题或视觉异常
            self.label_default.setPixmap(self.background_pixmap)
            self.label_default.setText("") # Clear text
        else:
            self.label_default.setText("WAITING FOR SIGNAL")
            self.label_default.setPixmap(QPixmap())

    def resizeEvent(self, event):
        """窗口大小改变时无需手动处理背景图，QLabel会自动处理"""
        super().resizeEvent(event)

    def stop_all(self):
        self.player.stop()
        self.video_widget.hide()
        self.image_label.hide()
        self.web_view.hide()
        self.web_view.setUrl(QUrl("about:blank")) # 清除网页内容
        self.label_default.show()
        self.current_pdf_doc = None
