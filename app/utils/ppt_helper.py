import win32com.client
import os
import time
import tempfile

def get_ppt_thumbnail(ppt_path):
    """
    将PPT的第一页导出为图片
    返回图片路径
    """
    ppt_path = os.path.abspath(ppt_path)
    if not os.path.exists(ppt_path):
        return None
        
    try:
        # 1. 获取 PPT 应用实例
        try:
            app = win32com.client.GetActiveObject("PowerPoint.Application")
        except:
            app = win32com.client.Dispatch("PowerPoint.Application")
            # app.Visible = True # 有些版本可能需要可见才能导出，但先尝试隐藏
            
        # 2. 检查是否已经打开
        pres = None
        is_already_open = False
        
        for p in app.Presentations:
            if p.FullName.lower() == ppt_path.lower():
                pres = p
                is_already_open = True
                break
        
        # 3. 如果没打开，则打开
        if not pres:
            pres = app.Presentations.Open(ppt_path, ReadOnly=True, Untitled=False, WithWindow=False)
            
        # 4. 导出第一页
        img_path = None
        if pres.Slides.Count > 0:
            # 使用临时文件
            temp_dir = tempfile.gettempdir()
            # 使用 hash 或文件名确保唯一性，避免冲突
            base_name = os.path.basename(ppt_path) + "_thumb.jpg"
            img_path = os.path.join(temp_dir, base_name)
            
            # Export(FileName, FilterName, ScaleWidth, ScaleHeight)
            # 导出高清一点的图，假设 1920x1080
            pres.Slides[1].Export(img_path, "JPG", 1920, 1080)
            
        # 5. 如果是我们手动打开的，则关闭
        if not is_already_open:
            pres.Close()
            
        return img_path
        
    except Exception as e:
        print(f"PPT Thumbnail Error: {e}")
        return None

class PptController:
    def __init__(self):
        self.ppt_app = None
        self.presentation = None
        
    def ensure_app(self):
        if not self.ppt_app:
            try:
                # 尝试连接已运行的 PPT
                self.ppt_app = win32com.client.GetActiveObject("PowerPoint.Application")
            except:
                # 启动新的 PPT
                self.ppt_app = win32com.client.Dispatch("PowerPoint.Application")
                self.ppt_app.Visible = True
                
    def open_presentation(self, path):
        self.ensure_app()
        path = os.path.abspath(path)
        
        # 1. 尝试查找已打开的演示文稿
        found_pres = None
        try:
            for pres in self.ppt_app.Presentations:
                if pres.FullName.lower() == path.lower():
                    found_pres = pres
                    break
        except:
            pass
            
        if found_pres:
            self.presentation = found_pres
            return

        # 2. 如果没找到，打开新的
        try:
            # 注意：不直接使用 Open 的返回值，因为它在某些情况下可能返回 COM 方法包装器而不是对象
            self.ppt_app.Presentations.Open(path, ReadOnly=True, Untitled=False, WithWindow=False)
        except Exception as e:
            print(f"PPT Open Error: {e}")
            
        # 3. 再次查找以确认获取到正确的对象
        time.sleep(0.5) # 给一点时间加载
        try:
            for pres in self.ppt_app.Presentations:
                if pres.FullName.lower() == path.lower():
                    self.presentation = pres
                    return
        except:
            pass
            
        print(f"Failed to open/find presentation: {path}")
        self.presentation = None
        
    def play_on_screen(self, screen_index=1):
        """
        在指定屏幕播放
        screen_index: 1 表示主屏，2 表示副屏 (PowerPoint 的逻辑)
        """
        if not self.presentation: return
        
        settings = self.presentation.SlideShowSettings
        settings.ShowPresenterView = False # 关闭演讲者视图
        
        # 尝试设置显示屏幕 (这通常依赖于系统识别的 Monitor ID)
        # 注意：PowerPoint 的 SlideShowSettings.Run() 会自动全屏
        # 如果需要精确控制，可能需要更复杂的 Windows API 操作
        
        try:
            self.presentation.SlideShowSettings.Run()
        except Exception as e:
            print(f"PPT Run Error: {e}")

    def next_slide(self):
        if self.presentation and self.presentation.SlideShowWindow:
            try:
                self.presentation.SlideShowWindow.View.Next()
            except:
                pass

    def prev_slide(self):
        if self.presentation and self.presentation.SlideShowWindow:
            try:
                self.presentation.SlideShowWindow.View.Previous()
            except:
                pass
                
    def stop(self):
        if self.presentation:
            try:
                self.presentation.SlideShowWindow.View.Exit()
            except:
                pass

ppt_controller = PptController()
