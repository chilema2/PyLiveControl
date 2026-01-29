
class AppState:
    def __init__(self):
        self.current_preview_path = None
        self.current_preview_type = None
        
        self.current_program_path = None
        self.current_program_type = None
        self.current_program_page = 0 # Track current page for PDF/PPT
        
        self.is_playing = False
        self.is_blackout = False
        
        self.default_background_path = None

# 全局单例
app_state = AppState()
