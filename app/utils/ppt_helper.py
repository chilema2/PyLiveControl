import win32com.client
import os
import time
import tempfile

def _get_ppt_app():
    """获取 PPT 应用程序实例，优先尝试 WPS"""
    app = None
    app_name = "Unknown"
    
    # 1. 优先尝试 WPS (Kwpp.Application)
    try:
        try:
            app = win32com.client.GetActiveObject("Kwpp.Application")
        except:
            app = win32com.client.Dispatch("Kwpp.Application")
        app_name = "WPS"
    except Exception as e_wps:
        # 2. 如果 WPS 失败，尝试 PowerPoint (PowerPoint.Application)
        try:
            try:
                app = win32com.client.GetActiveObject("PowerPoint.Application")
            except:
                app = win32com.client.Dispatch("PowerPoint.Application")
            app_name = "PowerPoint"
        except Exception as e_ppt:
            print(f"Failed to load PPT application. WPS Error: {e_wps}, PPT Error: {e_ppt}")
            return None, None
            
    return app, app_name

def get_ppt_thumbnail(ppt_path):
    """
    将PPT的第一页导出为图片
    返回图片路径
    """
    ppt_path = os.path.abspath(ppt_path)
    if not os.path.exists(ppt_path):
        return None
        
    try:
        # 检查缓存是否有效
        temp_dir = tempfile.gettempdir()
        base_name = os.path.basename(ppt_path) + "_thumb.jpg"
        img_path = os.path.join(temp_dir, base_name)
        
        if os.path.exists(img_path):
            ppt_mtime = os.path.getmtime(ppt_path)
            thumb_mtime = os.path.getmtime(img_path)
            if thumb_mtime > ppt_mtime:
                return img_path
        
        # 1. 获取 PPT 应用实例
        app, app_name = _get_ppt_app()
        if not app:
            return None
            
        # 2. 检查是否已经打开
        pres = None
        is_already_open = False
        
        try:
            for p in app.Presentations:
                if p.FullName.lower() == ppt_path.lower():
                    pres = p
                    is_already_open = True
                    break
        except:
            # WPS 某些版本或未启动完全时访问 Presentations 可能抛错
            pass
        
        # 3. 如果没打开，则打开
        if not pres:
            # WPS 的 Open 参数可能略有不同，但通常兼容
            pres = app.Presentations.Open(ppt_path, ReadOnly=True, Untitled=False, WithWindow=False)
            
        # 4. 导出第一页
        # img_path 已经在上面定义了
        if pres.Slides.Count > 0:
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
        # 检查现有 app 连接是否仍然有效
        if self.ppt_app:
            try:
                # 尝试访问一个属性来检测 COM 对象是否存活
                _ = self.ppt_app.Visible
            except:
                self.ppt_app = None
                
        if not self.ppt_app:
            self.ppt_app, _ = _get_ppt_app()
            if self.ppt_app:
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
