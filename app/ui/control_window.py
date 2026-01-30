from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QListWidget, QListWidgetItem, 
    QPushButton, QLabel, QSplitter, QFrame, QFileDialog, QGroupBox,
    QTreeWidget, QTreeWidgetItem, QStackedWidget, QSlider, QSpinBox,
    QSizePolicy, QInputDialog, QMessageBox, QDialog, QFormLayout, 
    QLineEdit, QDialogButtonBox, QToolTip, QHeaderView
)
from PyQt6.QtCore import Qt, pyqtSignal, QSize, QUrl, QPoint
from PyQt6.QtGui import QIcon, QColor, QPixmap, QImage
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
from PyQt6.QtMultimediaWidgets import QVideoWidget
from PyQt6.QtWebEngineWidgets import QWebEngineView
from core.app_state import app_state
from utils.ppt_helper import get_ppt_thumbnail
import fitz
import os
import configparser

class AddWebDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("添加网页")
        self.setMinimumWidth(400) # 放大窗口
        self.batch_data = [] # 存储批量导入的数据
        
        layout = QVBoxLayout(self)
        
        # 表单区域
        form_layout = QFormLayout()
        form_layout.setSpacing(10)
        
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("请输入网页显示名称")
        
        self.url_edit = QLineEdit()
        self.url_edit.setText("https://")
        self.url_edit.setPlaceholderText("请输入网页地址")
        
        # 加大字体
        self.name_edit.setStyleSheet("font-size: 14px; padding: 5px;")
        self.url_edit.setStyleSheet("font-size: 14px; padding: 5px;")
        
        form_layout.addRow(QLabel("显示名称:"), self.name_edit)
        form_layout.addRow(QLabel("网页地址:"), self.url_edit)
        
        layout.addLayout(form_layout)
        
        # 批量导入说明
        hint = QLabel("批量导入格式：名称,网址 (每行一条，支持txt文件)")
        hint.setStyleSheet("color: gray; font-size: 12px;")
        layout.addWidget(hint)
        
        # 批量导入按钮
        btn_batch = QPushButton("📂 批量导入")
        btn_batch.clicked.connect(self.import_batch)
        layout.addWidget(btn_batch)
        
        # 按钮区域
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("确认")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("取消")
        
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        
    def import_batch(self):
        path, _ = QFileDialog.getOpenFileName(self, "选择文本文件", "", "Text Files (*.txt);;All Files (*)")
        if path:
            try:
                count = 0
                with open(path, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        if not line: continue
                        
                        # 支持逗号、中文逗号、竖线、冒号分隔
                        name = ""
                        url = ""
                        
                        # 优先处理中文分隔符（最不容易混淆）
                        if '，' in line:
                            parts = line.split('，', 1)
                            name, url = parts[0].strip(), parts[1].strip()
                        elif '：' in line:
                            parts = line.split('：', 1)
                            name, url = parts[0].strip(), parts[1].strip()
                        elif '|' in line:
                            parts = line.split('|', 1)
                            name, url = parts[0].strip(), parts[1].strip()
                        elif ',' in line:
                            parts = line.split(',', 1)
                            name, url = parts[0].strip(), parts[1].strip()
                        elif ':' in line:
                            # 英文冒号需特殊处理，防止误切 http://
                            parts = line.split(':', 1)
                            prefix = parts[0].strip().lower()
                            # 如果冒号前是协议头(http/https/ftp)，则认为整行是URL
                            if prefix in ['http', 'https', 'ftp']:
                                url = line
                                name = "网页链接"
                            else:
                                name, url = parts[0].strip(), parts[1].strip()
                        else:
                            # 只有URL的情况
                            url = line
                            name = "网页链接"
                            
                        if url:
                            self.batch_data.append((name, url))
                            count += 1
                
                if count > 0:
                    QMessageBox.information(self, "导入成功", f"已读取 {count} 条记录，点击确认完成添加。")
                    self.accept()
                else:
                    QMessageBox.warning(self, "提示", "文件中未找到有效内容")
                    
            except Exception as e:
                QMessageBox.warning(self, "导入失败", str(e))

    def get_data(self):
        # 如果有批量数据，返回列表
        if self.batch_data:
            return self.batch_data
            
        # 否则返回单条输入 (作为列表)
        name = self.name_edit.text().strip()
        url = self.url_edit.text().strip()
        return [(name, url)]

class ResourceListWidget(QWidget):
    sig_resource_selected = pyqtSignal(str, str) # path, type
    sig_reset_visual = pyqtSignal() # 重置信号

    def __init__(self):
        super().__init__()
        self.current_visual_folder = None
        self.current_audio_folder = None
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        
        # --- 大屏控制 (Visual) ---
        visual_group = QGroupBox("演示素材")
        visual_group.setStyleSheet("font-weight: bold; font-size: 14px; border: 1px solid gray; margin-top: 10px;")
        visual_layout = QVBoxLayout(visual_group)
        visual_layout.setContentsMargins(5, 15, 5, 5) # Top margin for title
        
        # 按钮布局
        visual_btn_layout = QHBoxLayout()
        visual_btn_layout.setSpacing(5)
        
        btn_visual_folder = QPushButton("📁 打开文件夹")
        btn_visual_folder.setStyleSheet("font-weight: normal; font-size: 12px;")
        btn_visual_folder.clicked.connect(lambda: self.add_folder('visual'))
        visual_btn_layout.addWidget(btn_visual_folder)
        
        btn_visual_refresh = QPushButton("🔄 刷新")
        btn_visual_refresh.setStyleSheet("font-weight: normal; font-size: 12px;")
        btn_visual_refresh.setFixedWidth(60)
        btn_visual_refresh.clicked.connect(lambda: self.refresh_folder('visual'))
        visual_btn_layout.addWidget(btn_visual_refresh)

        btn_add_web = QPushButton("🌐 添加网页")
        btn_add_web.setStyleSheet("font-weight: normal; font-size: 12px;")
        btn_add_web.setFixedWidth(100) # 增加宽度
        btn_add_web.clicked.connect(self.add_web_shortcut)
        visual_btn_layout.addWidget(btn_add_web)
        
        visual_layout.addLayout(visual_btn_layout)
        
        self.tree_visual = QTreeWidget()
        self.tree_visual.setHeaderHidden(True)
        # 支持水平滚动
        self.tree_visual.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.tree_visual.header().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.tree_visual.header().setStretchLastSection(False)
        self.tree_visual.setStyleSheet("border: none;")
        self.tree_visual.itemClicked.connect(self.on_item_clicked)
        visual_layout.addWidget(self.tree_visual)
        
        layout.addWidget(visual_group, 1) # Stretch 1
        
        # --- 音频素材 (Audio) ---
        audio_group = QGroupBox("音频素材")
        audio_group.setStyleSheet("font-weight: bold; font-size: 14px; border: 1px solid gray; margin-top: 10px;")
        audio_layout = QVBoxLayout(audio_group)
        audio_layout.setContentsMargins(5, 15, 5, 5)
        
        # 按钮布局
        audio_btn_layout = QHBoxLayout()
        audio_btn_layout.setSpacing(5)
        
        btn_audio_folder = QPushButton("📁 打开文件夹")
        btn_audio_folder.setStyleSheet("font-weight: normal; font-size: 12px;")
        btn_audio_folder.clicked.connect(lambda: self.add_folder('audio'))
        audio_btn_layout.addWidget(btn_audio_folder)
        
        btn_audio_refresh = QPushButton("🔄 刷新")
        btn_audio_refresh.setStyleSheet("font-weight: normal; font-size: 12px;")
        btn_audio_refresh.setFixedWidth(60)
        btn_audio_refresh.clicked.connect(lambda: self.refresh_folder('audio'))
        audio_btn_layout.addWidget(btn_audio_refresh)
        
        audio_layout.addLayout(audio_btn_layout)
        
        self.tree_audio = QTreeWidget()
        self.tree_audio.setHeaderHidden(True)
        # 支持水平滚动
        self.tree_audio.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.tree_audio.header().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.tree_audio.header().setStretchLastSection(False)
        self.tree_audio.setStyleSheet("border: none;")
        self.tree_audio.itemClicked.connect(self.on_item_clicked)
        audio_layout.addWidget(self.tree_audio)
        
        layout.addWidget(audio_group, 1) # Stretch 1
        
        # 提示
        hint = QLabel("大屏支持: MP4, PDF, PPTX | 音频支持: MP3, WAV")
        hint.setStyleSheet("color: gray; font-size: 10px;")
        layout.addWidget(hint)
        
    def add_folder(self, category):
        folder = QFileDialog.getExistingDirectory(self, f"选择{category}文件夹")
        if folder:
            # 保存当前路径
            if category == 'visual':
                self.current_visual_folder = folder
            else:
                self.current_audio_folder = folder
                
            tree = self.tree_visual if category == 'visual' else self.tree_audio
            # 清空旧内容（如果需要每次覆盖）或者追加？通常“打开”可能是追加或覆盖
            # 用户习惯可能不同，这里假设是追加到根节点
            self.process_folder(folder, tree.invisibleRootItem(), category)

    def refresh_folder(self, category):
        """刷新文件夹内容"""
        folder_path = self.current_visual_folder if category == 'visual' else self.current_audio_folder
        
        if not folder_path or not os.path.exists(folder_path):
            return
            
        tree = self.tree_visual if category == 'visual' else self.tree_audio
        
        # 1. 清空 Tree
        tree.clear()
        
        # 2. 重新加载
        self.process_folder(folder_path, tree.invisibleRootItem(), category)
        
        # 3. 如果是演示素材，触发重置
        if category == 'visual':
            self.sig_reset_visual.emit()

    def add_web_shortcut(self):
        """手动添加网页快捷方式"""
        if not self.current_visual_folder or not os.path.exists(self.current_visual_folder):
            QMessageBox.warning(self, "提示", "请先打开演示素材文件夹")
            return

        dialog = AddWebDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data_list = dialog.get_data()
            if not data_list: return
            
            success_count = 0
            
            for name, url in data_list:
                if not url: continue
                if not name: name = "新网页"

                # 清理文件名
                safe_name = "".join([c for c in name if c.isalnum() or c in (' ', '-', '_')]).strip()
                if not safe_name:
                    safe_name = "web_shortcut"
                    
                # 避免文件名冲突逻辑移除，直接覆盖
                file_path = os.path.join(self.current_visual_folder, f"{safe_name}.url")
                
                try:
                    with open(file_path, 'w') as f:
                        f.write("[InternetShortcut]\n")
                        f.write(f"URL={url}\n")
                    success_count += 1
                except Exception as e:
                    print(f"Error creating shortcut for {name}: {e}")
            
            # 刷新列表
            self.refresh_folder('visual')
            
            # 如果是批量导入（超过1个），显示提示
            if len(data_list) > 1:
                QMessageBox.information(self, "操作完成", f"已成功添加 {success_count} 个网页快捷方式。")
            
    def process_folder(self, folder_path, parent_item, category):
        folder_name = os.path.basename(folder_path)
        # 创建文件夹节点
        folder_item = QTreeWidgetItem(parent_item)
        folder_item.setText(0, f"📁 {folder_name}")
        folder_item.setData(0, Qt.ItemDataRole.UserRole, folder_path)
        folder_item.setData(0, Qt.ItemDataRole.UserRole + 1, "folder")
        folder_item.setExpanded(True)
        
        # 遍历文件夹
        try:
            entries = os.listdir(folder_path)
            # 排序：文件夹在前，文件在后
            entries.sort(key=lambda x: (not os.path.isdir(os.path.join(folder_path, x)), x.lower()))
            
            has_valid_content = False
            for entry in entries:
                full_path = os.path.join(folder_path, entry)
                if os.path.isdir(full_path):
                    # 递归处理子文件夹
                    if self.process_folder(full_path, folder_item, category):
                        has_valid_content = True
                else:
                    # 处理文件
                    if self.is_valid_file(full_path, category):
                        self.add_file_item(full_path, folder_item, category)
                        has_valid_content = True
            
            return has_valid_content
        except Exception as e:
            print(f"Error reading folder {folder_path}: {e}")
            return False

    def is_valid_file(self, path, category):
        ext = os.path.splitext(path)[1].lower()
        if category == 'visual':
            return ext in ['.mp4', '.webm', '.avi', '.mov', '.mkv', '.flv', '.wmv', '.m4v', '.mpg', '.mpeg', '.pdf', '.ppt', '.pptx', '.pptm', '.pot', '.potx', '.pps', '.ppsx', '.png', '.jpg', '.jpeg', '.url']
        elif category == 'audio':
            return ext in ['.mp3', '.wav', '.ogg', '.flac', '.m4a', '.wma', '.aac']
        return False

    def add_file_item(self, path, parent_item, category):
        name = os.path.basename(path)
        ext = os.path.splitext(name)[1].lower()
        
        type_str = "UNKNOWN"
        icon_text = "📄"
        
        # 实际存储的路径（对于 .url 文件，这里存储目标网址）
        stored_path = path
        
        if category == 'visual':
            if ext in ['.mp4', '.webm', '.avi', '.mov', '.mkv', '.flv', '.wmv', '.m4v', '.mpg', '.mpeg']:
                type_str = "video"
                icon_text = "🎥"
            elif ext == '.pdf':
                type_str = "pdf"
                icon_text = "📑"
            elif ext in ['.ppt', '.pptx', '.pptm', '.pot', '.potx', '.pps', '.ppsx']:
                type_str = "ppt"
                icon_text = "📊"
            elif ext in ['.png', '.jpg', '.jpeg']:
                type_str = "image"
                icon_text = "🖼️"
            elif ext == '.url':
                type_str = "web"
                icon_text = "🌐"
                # 解析 URL
                found = False
                try:
                    config = configparser.ConfigParser()
                    config.read(path)
                    if 'InternetShortcut' in config and 'URL' in config['InternetShortcut']:
                        stored_path = config['InternetShortcut']['URL']
                        found = True
                except Exception:
                    pass
                
                if not found:
                    try:
                        # 尝试手动解析
                        with open(path, 'r') as f:
                            for line in f:
                                if line.strip().upper().startswith('URL='):
                                    stored_path = line.strip().split('=', 1)[1]
                                    break
                    except Exception as e:
                        print(f"Error parsing .url file {path}: {e}")
                
        elif category == 'audio':
            type_str = "audio"
            icon_text = "🎵"
            
        item = QTreeWidgetItem(parent_item)
        item.setText(0, f"{icon_text}  {name}")
        item.setData(0, Qt.ItemDataRole.UserRole, stored_path)
        item.setData(0, Qt.ItemDataRole.UserRole + 1, type_str)
        return item
        
    def on_item_clicked(self, item, column):
        path = item.data(0, Qt.ItemDataRole.UserRole)
        res_type = item.data(0, Qt.ItemDataRole.UserRole + 1)
        
        # 如果是文件夹，不触发预览，但可以切换展开状态（默认双击才会切换，单击不做操作）
        if res_type == "folder":
            return

        if not path or not res_type:
            return
            
        # 更新全局状态
        app_state.current_preview_path = path
        app_state.current_preview_type = res_type
        
        self.sig_resource_selected.emit(path, res_type)

class HoverSlider(QSlider):
    def __init__(self, orientation=Qt.Orientation.Horizontal, parent=None):
        super().__init__(orientation, parent)
        self.setMouseTracking(True)  # 开启鼠标追踪
        
    def mouseMoveEvent(self, event):
        # 计算鼠标位置对应的数值
        val = self.minimum() + (self.maximum() - self.minimum()) * event.pos().x() / self.width()
        val = int(val)
        
        # 格式化时间
        minutes = val // 60000
        seconds = (val % 60000) // 1000
        time_str = f"{minutes:02}:{seconds:02}"
        
        # 显示 Tooltip
        QToolTip.showText(self.mapToGlobal(QPoint(event.pos().x(), -30)), time_str, self)
        
        super().mouseMoveEvent(event)

class PreviewMonitor(QFrame):
    # 定义信号: loading_start, loading_finish
    sig_loading_start = pyqtSignal()
    sig_loading_finish = pyqtSignal()

    def __init__(self, title, color):
        super().__init__()
        self.setFrameShape(QFrame.Shape.Box)
        self.setLineWidth(2)
        self.setStyleSheet(f"border: 2px solid {color}; background-color: black;")
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # 标签
        self.label_tag = QLabel(title)
        self.label_tag.setStyleSheet(f"background-color: {color}; color: white; padding: 2px 5px; font-weight: bold;")
        self.label_tag.setFixedHeight(20)
        
        # 内容容器 (使用 StackedWidget 支持多类型)
        self.stack = QStackedWidget()
        
        # Index 0: 静态内容 (图片/文本/PDF预览)
        self.content_area = QLabel("NO SIGNAL")
        self.content_area.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.content_area.setStyleSheet("color: gray; border: none;")
        self.content_area.setScaledContents(False)
        self.content_area.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.stack.addWidget(self.content_area)
        
        # Index 1: 视频内容
        self.video_widget = QVideoWidget()
        self.video_widget.setStyleSheet("background-color: black;")
        self.stack.addWidget(self.video_widget)

        # Index 2: 网页
        self.web_view = QWebEngineView()
        self.web_view.page().setBackgroundColor(QColor("black"))
        self.web_view.setUrl(QUrl("about:blank")) # 初始化为 blank，避免首次点击时加载导致闪烁
        self.stack.addWidget(self.web_view)
        
        # 播放器
        self.media_player = QMediaPlayer()
        self.media_player.setVideoOutput(self.video_widget)
        self.audio_output = QAudioOutput()
        self.media_player.setAudioOutput(self.audio_output)
        self.audio_output.setVolume(0) # 监视器默认静音
        
        # 缓存 PDF 文档对象，避免频繁打开关闭
        self.current_pdf_doc = None
        self.current_pdf_path = None
        
        layout.addWidget(self.label_tag, 0, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        layout.addWidget(self.stack, 1)
        
    def update_content(self, path, res_type, page_index=0, auto_play=False):
        # 先停止视频
        self.media_player.stop()
        
        if not path:
            self.stack.setCurrentIndex(0)
            self.content_area.setText("NO SIGNAL")
            self.content_area.setPixmap(QPixmap()) # 清除图片
            if self.web_view.url().toString() != "about:blank":
                self.web_view.setUrl(QUrl("about:blank")) # 清除网页内容
            return
            
        # 尝试显示预览
        try:
            if res_type == 'video':
                if self.web_view.url().toString() != "about:blank":
                    self.web_view.setUrl(QUrl("about:blank")) # 切换到其他类型时清除网页
                self.stack.setCurrentIndex(1)
                self.media_player.setSource(QUrl.fromLocalFile(path))
                
                if auto_play:
                    self.media_player.setLoops(QMediaPlayer.Loops.Infinite) # PGM 循环播放？通常直播不循环，但这里是为了保持显示
                    # 实际上 PGM 应该只播放一次然后结束，但为了监视效果，这里先保持默认行为
                    # 或者跟随大屏？这里先设为播放
                    self.media_player.play()
                else:
                    # PVW 模式：加载但不播放，或者播放一帧暂停
                    self.media_player.play()
                    self.media_player.pause()
                    self.media_player.setPosition(0)
                
            elif res_type == 'pdf':
                if self.web_view.url().toString() != "about:blank":
                    self.web_view.setUrl(QUrl("about:blank"))
                self.stack.setCurrentIndex(0)
                
                # 使用缓存的文档对象
                if self.current_pdf_path != path or self.current_pdf_doc is None:
                    if self.current_pdf_doc:
                        self.current_pdf_doc.close()
                    self.current_pdf_doc = fitz.open(path)
                    self.current_pdf_path = path
                
                doc = self.current_pdf_doc
                
                # 边界检查
                if page_index < 0: page_index = 0
                if page_index >= len(doc): page_index = len(doc) - 1
                
                page = doc.load_page(page_index)
                pix = page.get_pixmap(matrix=fitz.Matrix(0.5, 0.5)) # 缩小预览
                img = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format.Format_RGB888)
                pixmap = QPixmap.fromImage(img)
                self.content_area.setPixmap(pixmap.scaled(
                    self.content_area.size(), 
                    Qt.AspectRatioMode.KeepAspectRatio, 
                    Qt.TransformationMode.SmoothTransformation
                ))
                # doc.close() # 不要关闭，保持缓存
            
            elif res_type == 'image':
                if self.web_view.url().toString() != "about:blank":
                    self.web_view.setUrl(QUrl("about:blank"))
                self.stack.setCurrentIndex(0)
                pixmap = QPixmap(path)
                self.content_area.setPixmap(pixmap.scaled(
                    self.content_area.size(), 
                    Qt.AspectRatioMode.KeepAspectRatio, 
                    Qt.TransformationMode.SmoothTransformation
                ))
                self.content_area.setText("")

            elif res_type == 'ppt':
                 if self.web_view.url().toString() != "about:blank":
                     self.web_view.setUrl(QUrl("about:blank"))
                 self.stack.setCurrentIndex(0)
                 self.content_area.setText("Loading Preview...")
                 
                 # 尝试获取PPT首页预览图
                 thumb_path = get_ppt_thumbnail(path)
                 if thumb_path and os.path.exists(thumb_path):
                     pixmap = QPixmap(thumb_path)
                     self.content_area.setPixmap(pixmap.scaled(
                        self.content_area.size(), 
                        Qt.AspectRatioMode.KeepAspectRatio, 
                        Qt.TransformationMode.SmoothTransformation
                     ))
                     self.content_area.setText("")
                 else:
                     self.content_area.setText(f"📊 PPT READY\n{os.path.basename(path)}")
                     self.content_area.setStyleSheet("color: white; font-size: 14px;")
                     self.content_area.setPixmap(QPixmap())

            elif res_type == 'web':
                self.stack.setCurrentIndex(2)
                if self.web_view.url() != QUrl(path):
                    self.web_view.setUrl(QUrl(path))
                 
        except Exception as e:
            print(f"Preview Error: {e}")
            self.stack.setCurrentIndex(0)
            self.content_area.setText(f"Loaded: {os.path.basename(path)}\nType: {res_type}\nError: {str(e)}")

class ControlPanel(QWidget):
    # 定义信号
    sig_take = pyqtSignal(str, str) # path, res_type
    
    # 视频控制信号
    sig_video_play = pyqtSignal()
    sig_video_replay = pyqtSignal()
    sig_video_vol = pyqtSignal(int)
    sig_video_seek = pyqtSignal(int) # 新增：视频跳转信号

    # PDF 控制信号
    sig_pdf_prev = pyqtSignal()
    sig_pdf_next = pyqtSignal()
    sig_pdf_goto = pyqtSignal(int)
    
    # PPT 控制信号
    sig_ppt_prev = pyqtSignal()
    sig_ppt_next = pyqtSignal()
    
    # 黑屏/背景信号
    sig_black_screen = pyqtSignal()
    
    # Loading state signal
    sig_loading = pyqtSignal(bool)

    def __init__(self):
        super().__init__()
        layout = QHBoxLayout(self)
        
        # 左侧：资源库
        self.resource_list = ResourceListWidget()
        self.resource_list.sig_resource_selected.connect(self.on_resource_selected)
        self.resource_list.sig_reset_visual.connect(self.on_visual_reset)
        layout.addWidget(self.resource_list, 1)
        
        # 中间：监视器与 TAKE
        center_layout = QVBoxLayout()
        
        # PVW
        self.pvw = PreviewMonitor("PVW (预监)", "green")
        
        # 连接 PVW 视频信号 (改为连接 PGM)
        # self.pvw.media_player.positionChanged.connect(self.on_video_position_changed)
        # self.pvw.media_player.durationChanged.connect(self.on_video_duration_changed)
        
        center_layout.addWidget(self.pvw, 4)
        
        # TAKE 栏
        take_bar = QHBoxLayout()
        self.btn_take = QPushButton("TAKE (推送)")
        self.btn_take.setFixedHeight(50)
        self.btn_take.clicked.connect(self.on_take)
        self.btn_take.setStyleSheet("""
            QPushButton {
                background-color: #d32f2f; 
                color: white; 
                font-size: 18px; 
                font-weight: bold;
                border-radius: 5px;
            }
            QPushButton:hover { background-color: #b71c1c; }
            QPushButton:pressed { background-color: #f44336; }
        """)
        take_bar.addStretch()
        take_bar.addWidget(self.btn_take, 2)
        take_bar.addStretch()
        center_layout.addLayout(take_bar, 1)
        
        # PGM
        self.pgm = PreviewMonitor("PGM (直播)", "red")
        
        # 连接 PGM 视频信号 (用于更新进度条)
        self.pgm.media_player.positionChanged.connect(self.on_video_position_changed)
        self.pgm.media_player.durationChanged.connect(self.on_video_duration_changed)
        
        center_layout.addWidget(self.pgm, 4)
        
        layout.addLayout(center_layout, 2)
        
        # 右侧：控制区
        right_panel = QGroupBox("播放控制")
        right_panel.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 1px solid gray;
                border-radius: 5px;
                margin-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 3px;
            }
        """)
        self.right_layout = QVBoxLayout(right_panel)
        self.right_layout.setSpacing(15) # 增加控件间距
        
        # 视频控制组
        self.video_controls = QWidget()
        v_layout = QVBoxLayout(self.video_controls)
        v_layout.setContentsMargins(0, 0, 0, 0)
        
        self.btn_play = QPushButton("▶ 播放")
        self.btn_play.setMinimumHeight(40)
        self.btn_play.clicked.connect(self.on_play_clicked)
        
        self.btn_replay = QPushButton("🔄 重新播放")
        self.btn_replay.setMinimumHeight(40)
        self.btn_replay.clicked.connect(self.on_replay_clicked)
        
        # 视频进度条
        video_progress_layout = QHBoxLayout()
        video_progress_layout.addWidget(QLabel("进度:"))
        self.slider_video_progress = HoverSlider(Qt.Orientation.Horizontal) # 使用 HoverSlider
        self.slider_video_progress.setRange(0, 0)
        self.slider_video_progress.valueChanged.connect(self.on_video_slider_value_changed)
        video_progress_layout.addWidget(self.slider_video_progress)
        
        self.lbl_video_time = QLabel("00:00 / 00:00")
        self.lbl_video_time.setStyleSheet("color: #ecf0f1; font-size: 12px;")
        video_progress_layout.addWidget(self.lbl_video_time)
        
        v_layout.addWidget(self.btn_play)
        v_layout.addWidget(self.btn_replay)
        
        # 增加间距
        v_layout.addSpacing(10)
        v_layout.addLayout(video_progress_layout)
        v_layout.addSpacing(10)
        
        # 视频音量控制
        video_vol_layout = QHBoxLayout()
        video_vol_layout.addWidget(QLabel("音量:"))
        self.slider_video_vol = QSlider(Qt.Orientation.Horizontal)
        self.slider_video_vol.setRange(0, 100)
        self.slider_video_vol.setValue(100) # 默认满音量
        self.slider_video_vol.valueChanged.connect(self.on_video_vol)
        video_vol_layout.addWidget(self.slider_video_vol)
        v_layout.addLayout(video_vol_layout)
        
        self.video_controls.hide() # 默认隐藏
        
        # PDF 控制组
        self.pdf_controls = QWidget()
        p_layout = QVBoxLayout(self.pdf_controls)
        p_layout.setContentsMargins(0, 0, 0, 0)
        p_layout.setSpacing(10)
        
        # 上一页/下一页
        row1 = QHBoxLayout()
        row1.setSpacing(10)
        self.btn_prev = QPushButton("◀ 上一页")
        self.btn_prev.setMinimumHeight(45)
        self.btn_prev.setStyleSheet("font-size: 14px;")
        self.btn_prev.clicked.connect(self.on_pdf_prev)
        
        self.btn_next = QPushButton("下一页 ▶")
        self.btn_next.setMinimumHeight(45)
        self.btn_next.setStyleSheet("font-size: 14px;")
        self.btn_next.clicked.connect(self.on_pdf_next)
        
        row1.addWidget(self.btn_prev)
        row1.addWidget(self.btn_next)
        
        # 跳转
        row2 = QHBoxLayout()
        from PyQt6.QtWidgets import QSpinBox
        self.spin_page = QSpinBox()
        self.spin_page.setMinimumHeight(35)
        self.spin_page.setFixedWidth(80) # 固定宽度，避免过宽
        self.spin_page.setMinimum(1)
        self.spin_page.setMaximum(9999)
        self.spin_page.setStyleSheet("font-size: 14px;")
        
        self.btn_goto = QPushButton("跳转")
        self.btn_goto.setMinimumHeight(35)
        self.btn_goto.setFixedWidth(80) # 增加宽度方便点击
        self.btn_goto.clicked.connect(self.on_pdf_goto)
        
        row2.addWidget(QLabel("页码:"))
        row2.addWidget(self.spin_page)
        row2.addWidget(self.btn_goto)
        row2.addStretch() # 向左对齐
        
        p_layout.addLayout(row1)
        p_layout.addLayout(row2)
        self.pdf_controls.hide() # 默认隐藏
        
        # PPT 控制组
        self.ppt_controls = QWidget()
        ppt_layout = QVBoxLayout(self.ppt_controls)
        ppt_layout.setContentsMargins(0, 0, 0, 0)
        ppt_layout.setSpacing(10)
        
        ppt_row = QHBoxLayout()
        ppt_row.setSpacing(10)
        
        self.btn_ppt_prev = QPushButton("◀ 上一页")
        self.btn_ppt_prev.setMinimumHeight(45)
        self.btn_ppt_prev.setStyleSheet("font-size: 14px;")
        self.btn_ppt_prev.clicked.connect(self.on_ppt_prev)
        
        self.btn_ppt_next = QPushButton("下一页 ▶")
        self.btn_ppt_next.setMinimumHeight(45)
        self.btn_ppt_next.setStyleSheet("font-size: 14px;")
        self.btn_ppt_next.clicked.connect(self.on_ppt_next)
        
        ppt_row.addWidget(self.btn_ppt_prev)
        ppt_row.addWidget(self.btn_ppt_next)
        
        ppt_layout.addLayout(ppt_row)
        self.ppt_controls.hide()

        # 音频控制组
        self.audio_controls = QWidget()
        audio_layout = QVBoxLayout(self.audio_controls)
        audio_layout.setContentsMargins(0, 0, 0, 0)
        # audio_layout.setSpacing(10) # 保持默认或根据需要调整

        # 音频文件名
        self.lbl_audio_name = QLabel("未选择音频")
        self.lbl_audio_name.setWordWrap(True)
        self.lbl_audio_name.setStyleSheet("color: #ecf0f1; font-size: 14px; font-weight: bold;")
        audio_layout.addWidget(self.lbl_audio_name)

        # 播放按钮
        self.btn_audio_play = QPushButton("▶ 播放")
        self.btn_audio_play.setMinimumHeight(40)
        self.btn_audio_play.clicked.connect(self.on_audio_play)
        audio_layout.addWidget(self.btn_audio_play)

        # 重新播放按钮
        self.btn_audio_replay = QPushButton("🔄 重新播放")
        self.btn_audio_replay.setMinimumHeight(40)
        self.btn_audio_replay.clicked.connect(self.on_audio_replay_clicked)
        audio_layout.addWidget(self.btn_audio_replay)

        # 增加间距
        audio_layout.addSpacing(10)

        # 进度条
        progress_layout = QHBoxLayout()
        progress_layout.addWidget(QLabel("进度:"))
        self.slider_audio_progress = HoverSlider(Qt.Orientation.Horizontal) # 使用 HoverSlider
        self.slider_audio_progress.setRange(0, 0)
        self.slider_audio_progress.valueChanged.connect(self.on_audio_slider_value_changed)
        progress_layout.addWidget(self.slider_audio_progress)
        
        self.lbl_audio_time = QLabel("00:00 / 00:00")
        self.lbl_audio_time.setStyleSheet("color: #ecf0f1; font-size: 12px;")
        progress_layout.addWidget(self.lbl_audio_time)
        
        audio_layout.addLayout(progress_layout)

        # 增加间距
        audio_layout.addSpacing(10)

        # 音量
        vol_layout = QHBoxLayout()
        vol_layout.addWidget(QLabel("音量:"))
        self.slider_audio_vol = QSlider(Qt.Orientation.Horizontal)
        self.slider_audio_vol.setRange(0, 100)
        self.slider_audio_vol.setValue(50)
        self.slider_audio_vol.valueChanged.connect(self.on_audio_vol)
        vol_layout.addWidget(self.slider_audio_vol)
        
        audio_layout.addLayout(vol_layout)
        
        self.audio_controls.hide()

        # 独立音频播放器 (Control Panel Only)
        self.audio_player = QMediaPlayer()
        self.audio_output = QAudioOutput()
        self.audio_player.setAudioOutput(self.audio_output)
        self.audio_output.setVolume(0.5)
        
        # 连接音频信号
        self.audio_player.positionChanged.connect(self.on_audio_position_changed)
        self.audio_player.durationChanged.connect(self.on_audio_duration_changed)

        # 通用控制 (Blackout) - 放在最上方或显眼位置，这里调整到布局中
        self.btn_black = QPushButton("⛔ BLACKOUT (黑屏/背景)")
        self.btn_black.setMinimumHeight(50)
        self.btn_black.setStyleSheet("""
            QPushButton {
                background-color: #212121; 
                color: #ff5252; 
                font-weight: bold; 
                font-size: 14px;
                border: 2px solid #ff5252;
                border-radius: 5px;
            }
            QPushButton:hover { background-color: #330000; }
            QPushButton:pressed { background-color: #ff5252; color: white; }
        """)
        self.btn_black.clicked.connect(self.on_black_screen)

        # 添加到布局 (调整顺序：Blackout -> Controls -> Stretch)
        self.right_layout.addWidget(self.btn_black)
        self.right_layout.addWidget(self.video_controls)
        self.right_layout.addWidget(self.pdf_controls)
        self.right_layout.addWidget(self.ppt_controls)
        self.right_layout.addWidget(self.audio_controls)
        self.right_layout.addStretch()
        
        layout.addWidget(right_panel, 1)

    def on_ppt_prev(self):
        self.sig_ppt_prev.emit()

    def on_ppt_next(self):
        self.sig_ppt_next.emit()

    def on_pdf_prev(self):
        if app_state.current_program_type == 'pdf':
            app_state.current_program_page = max(0, app_state.current_program_page - 1)
            # 更新 PGM
            self.pgm.update_content(app_state.current_program_path, 'pdf', app_state.current_program_page)
            # 更新 SpinBox
            self.spin_page.setValue(app_state.current_program_page + 1)
            # 发送信号
            self.sig_pdf_prev.emit()

    def on_pdf_next(self):
        if app_state.current_program_type == 'pdf':
            app_state.current_program_page += 1
            # 更新 PGM (注意：这里无法精确知道 PDF 总页数，除非预先加载 doc，但 update_content 内部有边界检查)
            # 为了更好的体验，最好是在 update_content 返回实际页码，或者这里先乐观更新
            self.pgm.update_content(app_state.current_program_path, 'pdf', app_state.current_program_page)
            # 更新 SpinBox
            self.spin_page.setValue(app_state.current_program_page + 1)
            # 发送信号
            self.sig_pdf_next.emit()

    def on_pdf_goto(self):
        page_num = self.spin_page.value()
        if app_state.current_program_type == 'pdf':
            app_state.current_program_page = page_num - 1
            self.pgm.update_content(app_state.current_program_path, 'pdf', app_state.current_program_page)
            self.sig_pdf_goto.emit(page_num)

    def on_resource_selected(self, path, res_type):
        if res_type == 'audio':
            # 音频模式：不更新 PVW，只更新控制面板
            self.video_controls.hide()
            self.pdf_controls.hide()
            self.ppt_controls.hide()
            self.btn_black.hide() # 隐藏黑屏按钮
            self.audio_controls.show()
            
            # 加载音频
            self.lbl_audio_name.setText(os.path.basename(path))
            self.audio_player.setSource(QUrl.fromLocalFile(path))
            self.btn_audio_play.setText("▶ 播放")
            
        else:
            # 视觉模式：正常更新 PVW
            self.audio_controls.hide()
            self.audio_player.stop() # 停止音频
            self.btn_black.show() # 显示黑屏按钮
            
            self.pvw.update_content(path, res_type, auto_play=False)
            
            # 显示/隐藏对应的控制面板
            if res_type == 'video':
                self.video_controls.show()
                self.pdf_controls.hide()
                self.ppt_controls.hide()
            elif res_type == 'pdf':
                self.video_controls.hide()
                self.pdf_controls.show()
                self.ppt_controls.hide()
                self.spin_page.setValue(1)
            elif res_type == 'ppt':
                self.video_controls.hide()
                self.pdf_controls.hide()
                self.ppt_controls.show()
            else:
                self.video_controls.hide()
                self.pdf_controls.hide()
                self.ppt_controls.hide()

    def on_take(self):
        # 获取当前预览的资源
        path = app_state.current_preview_path
        res_type = app_state.current_preview_type
        
        # 音频不需要 TAKE，也不需要推送到 PGM
        if res_type == 'audio':
            return
        
        if path and res_type:
            # 发送信号
            self.sig_take.emit(path, res_type)
            
            # 更新 PGM 状态
            app_state.current_program_path = app_state.current_preview_path
            app_state.current_program_type = app_state.current_preview_type
            
            # 如果是 PDF，重置页码
            if app_state.current_program_type == 'pdf':
                app_state.current_program_page = 0
                self.spin_page.setValue(1)
            
            # 更新 PGM UI (自动播放 -> False)
            self.pgm.update_content(app_state.current_program_path, app_state.current_program_type, app_state.current_program_page, auto_play=False)
            
            # 切换控制面板
            if res_type == 'video':
                self.video_controls.show()
                self.pdf_controls.hide()
                self.ppt_controls.hide()
            elif res_type == 'pdf':
                self.video_controls.hide()
                self.pdf_controls.show()
                self.ppt_controls.hide()
            elif res_type == 'ppt':
                self.video_controls.hide()
                self.pdf_controls.hide()
                self.ppt_controls.show()
            else:
                self.video_controls.hide()
                self.pdf_controls.hide()
                self.ppt_controls.hide()

    def on_play_clicked(self):
        self.sig_video_play.emit()
        # 同步 PGM 播放状态
        if self.pgm.media_player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.pgm.media_player.pause()
            self.btn_play.setText("▶ 播放")
        else:
            self.pgm.media_player.play()
            self.btn_play.setText("⏸ 暂停")

    def on_replay_clicked(self):
        self.sig_video_replay.emit()
        # 同步 PGM 重播
        self.pgm.media_player.setPosition(0)
        self.pgm.media_player.play()
        self.pgm.stack.setCurrentIndex(1) # 确保显示视频层

    def on_video_vol(self, value):
        # 同时调整 PGM 和 发送信号给 DisplayWindow
        # value is 0-100, setVolume expects 0.0-1.0
        self.pgm.audio_output.setVolume(value / 100.0)
        self.sig_video_vol.emit(value)

    def update_video_time_label(self, current, total):
        self.lbl_video_time.setText(f"{self.format_time(current)} / {self.format_time(total)}")

    def on_video_position_changed(self, position):
        # 只在视频模式下更新 (检查 PGM 是否在播放视频可能更准确，但这里沿用全局状态)
        if app_state.current_preview_type != 'video':
            return
            
        if not self.slider_video_progress.isSliderDown():
            self.slider_video_progress.blockSignals(True)
            self.slider_video_progress.setValue(position)
            self.slider_video_progress.blockSignals(False)
        self.update_video_time_label(position, self.pgm.media_player.duration())

    def on_video_duration_changed(self, duration):
        self.slider_video_progress.setRange(0, duration)
        self.update_video_time_label(self.pgm.media_player.position(), duration)
        
    def on_video_slider_value_changed(self, value):
        # 用户拖动进度条，跳转视频
        # 移除 PVW 跳转，避免干扰预览，并解决回弹问题
        # self.pvw.media_player.setPosition(value) 
        
        # 暂停 PVW 播放，防止信号回弹
        self.pvw.media_player.pause()
        self.btn_play.setText("▶ 播放") # 假设视频控制区有 btn_play，需确认变量名
        
        self.update_video_time_label(value, self.pvw.media_player.duration())
        
        # 同步 PGM 播放进度
        # 当用户调整预览进度时，如果直播窗口也在播放内容（通常是 TAKE 后的状态），也应同步
        # 这里简单处理：只要 PGM 媒体播放器已加载媒体，就尝试同步进度
        if self.pgm.media_player.mediaStatus() in [
            QMediaPlayer.MediaStatus.BufferedMedia, 
            QMediaPlayer.MediaStatus.LoadedMedia,
            QMediaPlayer.MediaStatus.BufferingMedia
        ]:
            self.pgm.media_player.setPosition(value)
            
        # 发送信号同步副屏 (DisplayWindow)
        self.sig_video_seek.emit(value)

    def on_black_screen(self):
        # 更新 PGM 为背景图或黑屏
        if app_state.default_background_path:
            self.pgm.update_content(app_state.default_background_path, 'image')
        else:
            self.pgm.update_content(None, None)
        self.sig_black_screen.emit()

    def on_audio_play(self):
        if self.audio_player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.audio_player.pause()
            self.btn_audio_play.setText("▶ 播放")
        else:
            self.audio_player.play()
            self.btn_audio_play.setText("⏸ 暂停")

    def on_audio_replay_clicked(self):
        """音频重新播放"""
        self.audio_player.setPosition(0)
        self.audio_player.play()
        self.btn_audio_play.setText("⏸ 暂停")

    def on_audio_vol(self, value):
        # value is 0-100, setVolume expects 0.0-1.0
        self.audio_output.setVolume(value / 100.0)

    def on_media_finished(self):
        """当副屏视频播放结束时，同步更新 PGM 为背景图"""
        if app_state.default_background_path:
            self.pgm.update_content(app_state.default_background_path, 'image')
        else:
            self.pgm.update_content(None, None)

    def on_visual_reset(self):
        """处理演示素材重置信号"""
        # 1. 清空 PVW
        self.pvw.update_content(None, None)
        
        # 2. 清空 PGM / 恢复背景 (复用黑屏逻辑)
        self.on_black_screen()
        
        # 3. 隐藏所有控制面板
        self.video_controls.hide()
        self.pdf_controls.hide()
        self.ppt_controls.hide()
        self.audio_controls.hide()
        self.btn_black.show()
        
        # 4. 停止所有媒体播放（如果需要）
        self.audio_player.stop()
        self.btn_audio_play.setText("▶ 播放")
        self.lbl_audio_name.setText("未选择音频")
        self.slider_audio_progress.setValue(0)
        self.lbl_audio_time.setText("00:00 / 00:00")
        self.slider_video_progress.setValue(0)
        self.lbl_video_time.setText("00:00 / 00:00")

    def format_time(self, ms):
        seconds = (ms // 1000) % 60
        minutes = (ms // 60000)
        return f"{minutes:02}:{seconds:02}"
        
    def update_audio_time_label(self, current, total):
        self.lbl_audio_time.setText(f"{self.format_time(current)} / {self.format_time(total)}")

    def on_audio_position_changed(self, position):
        if not self.slider_audio_progress.isSliderDown():
            self.slider_audio_progress.blockSignals(True)
            self.slider_audio_progress.setValue(position)
            self.slider_audio_progress.blockSignals(False)
        self.update_audio_time_label(position, self.audio_player.duration())

    def on_audio_duration_changed(self, duration):
        self.slider_audio_progress.setRange(0, duration)
        self.update_audio_time_label(self.audio_player.position(), duration)
        
    def on_audio_slider_value_changed(self, value):
        # 只有在用户交互时才会触发此逻辑 (因为自动更新时我们 blockSignals 了)
        self.audio_player.setPosition(value)
        self.update_audio_time_label(value, self.audio_player.duration())

