import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional
from PySide6.QtCore import QSettings, QStandardPaths, QSize, QPoint
from PySide6.QtGui import QColor

class SettingsManager:
    """Centralized settings management for the video downloader application"""
    
    def __init__(self, organization: str = "VideoDownloader", application: str = "VideoDownloader"):
        self.qsettings = QSettings(organization, application)
        self.defaults = self._get_default_settings()
        
    def _get_default_settings(self) -> Dict[str, Any]:
        """Define all default settings"""
        downloads_path = QStandardPaths.writableLocation(QStandardPaths.DownloadLocation)
        default_download_dir = str(Path(downloads_path) / "VideoDownloader")
        
        return {
            # Window settings
            "window/size": QSize(900, 700),
            "window/position": QPoint(100, 100),
            "window/maximized": False,
            "window/geometry": b"",
            
            # Download settings
            "download/default_directory": default_download_dir,
            "download/max_concurrent": 3,
            "download/auto_start": False,
            "download/remove_incomplete": True,
            "download/segment_duration": 10,
            "download/retry_attempts": 3,
            "download/retry_delay": 5,
            "download/timeout": 30,
            
            # Video settings
            "video/default_quality": "Best Quality",
            "video/default_format": "MP4",
            "video/audio_only": False,
            "video/download_subtitles": False,
            "video/download_thumbnail": True,
            "video/embed_metadata": True,
            "video/prefer_mp4": True,
            "video/keep_original_format": False,
            
            # Audio settings
            "audio/bitrate": 192,
            "audio/format": "mp3",
            "audio/extract_audio": False,
            
            # Network settings
            "network/proxy_enabled": False,
            "network/proxy_url": "",
            "network/proxy_username": "",
            "network/proxy_password": "",
            "network/rate_limit": 0,  # 0 = unlimited
            "network/user_agent": "",
            
            # YouTube DL settings
            "ytdlp/update_automatically": True,
            "ytdlp/cookies_file": "",
            "ytdlp/use_cookies": False,
            "ytdlp/ignore_errors": True,
            "ytdlp/no_overwrites": True,
            "ytdlp/continue_download": True,
            
            # Application behavior
            "behavior/start_minimized": False,
            "behavior/minimize_to_tray": True,
            "behavior/close_to_tray": False,
            "behavior/auto_update_check": True,
            "behavior/check_interval_days": 7,
            "behavior/confirm_exit": True,
            "behavior/confirm_cancel": True,
            "behavior/play_sound_on_complete": True,
            "behavior/show_notifications": True,
            "behavior/notification_duration": 5,
            
            # UI settings
            "ui/theme": "system",  # system, light, dark
            "ui/language": "en",
            "ui/font_size": 9,
            "ui/show_advanced_options": False,
            "ui/compact_mode": False,
            "ui/tab_position": 0,  # 0=North, 1=South, 2=West, 3=East
            "ui/toolbar_visible": True,
            "ui/statusbar_visible": True,
            
            # History settings
            "history/enabled": True,
            "history/max_entries": 100,
            "history/clear_on_exit": False,
            "history/export_format": "json",  # json, csv, txt
            "history/last_export_path": "",
            
            # Hotkey settings
            "hotkeys/new_download": "Ctrl+N",
            "hotkeys/paste_url": "Ctrl+V",
            "hotkeys/start_download": "Ctrl+D",
            "hotkeys/pause_resume": "Ctrl+P",
            "hotkeys/cancel_download": "Ctrl+W",
            "hotkeys/open_folder": "Ctrl+O",
            "hotkeys/quit": "Ctrl+Q",
            
            # Template settings
            "templates/video_filename": "%(title)s.%(ext)s",
            "templates/audio_filename": "%(title)s.%(ext)s",
            "templates/playlist_filename": "%(playlist_title)s/%(title)s.%(ext)s",
            "templates/subtitles_filename": "%(title)s.%(_lang)s.%(ext)s",
            
            # Recent files and URLs
            "recent/download_dirs": [],
            "recent/urls": [],
            "recent/files": [],
            "recent/max_recent": 10,
            
            # Advanced settings
            "advanced/debug_mode": False,
            "advanced/log_level": "INFO",  # DEBUG, INFO, WARNING, ERROR
            "advanced/log_to_file": True,
            "advanced/ffmpeg_path": "",
            "advanced/ytdlp_path": "",
            "advanced/custom_arguments": "",
            
            # Platform-specific settings
            "platform/windows/associate_file_types": True,
            "platform/windows/add_to_context_menu": False,
            "platform/linux/use_system_notifications": True,
            "platform/macos/show_in_dock": True,
        }
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get a setting value with fallback to default"""
        if default is None:
            default = self.defaults.get(key)
        
        value = self.qsettings.value(key, default)
        
        # Convert QVariant to Python types if needed
        if hasattr(value, 'toPoint'):
            return value.toPoint()
        elif hasattr(value, 'toSize'):
            return value.toSize()
        elif hasattr(value, 'toByteArray'):
            return bytes(value.toByteArray()).decode('utf-8')
        
        return value
    
    def set(self, key: str, value: Any) -> None:
        """Set a setting value"""
        self.qsettings.setValue(key, value)
    
    def reset(self, key: str = None) -> None:
        """Reset settings to defaults"""
        if key:
            default_value = self.defaults.get(key)
            if default_value is not None:
                self.set(key, default_value)
        else:
            # Reset all settings
            for key, value in self.defaults.items():
                self.set(key, value)
    
    def remove(self, key: str) -> None:
        """Remove a specific setting"""
        self.qsettings.remove(key)
    
    def sync(self) -> None:
        """Force sync settings to disk"""
        self.qsettings.sync()
    
    def get_all_settings(self) -> Dict[str, Any]:
        """Get all current settings as a dictionary"""
        settings = {}
        for key in self.defaults.keys():
            settings[key] = self.get(key)
        return settings
    
    def export_settings(self, filepath: str) -> bool:
        """Export settings to JSON file"""
        try:
            settings_dict = self.get_all_settings()
            
            # Convert non-serializable objects
            for key, value in settings_dict.items():
                if isinstance(value, (QSize, QPoint)):
                    settings_dict[key] = [value.width(), value.height()] if isinstance(value, QSize) else [value.x(), value.y()]
                elif isinstance(value, (bytes, bytearray)):
                    settings_dict[key] = value.decode('utf-8')
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(settings_dict, f, indent=2, ensure_ascii=False)
            
            # Update last export path
            self.set("history/last_export_path", filepath)
            return True
            
        except Exception as e:
            print(f"Error exporting settings: {e}")
            return False
    
    def import_settings(self, filepath: str) -> bool:
        """Import settings from JSON file"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                imported_settings = json.load(f)
            
            # Validate and apply settings
            for key, value in imported_settings.items():
                if key in self.defaults:
                    # Convert back to Qt types if needed
                    default_value = self.defaults[key]
                    if isinstance(default_value, QSize) and isinstance(value, list) and len(value) == 2:
                        value = QSize(value[0], value[1])
                    elif isinstance(default_value, QPoint) and isinstance(value, list) and len(value) == 2:
                        value = QPoint(value[0], value[1])
                    
                    self.set(key, value)
            
            self.sync()
            return True
            
        except Exception as e:
            print(f"Error importing settings: {e}")
            return False
    
    # Convenience methods for common settings
    
    @property
    def download_directory(self) -> str:
        return self.get("download/default_directory")
    
    @download_directory.setter
    def download_directory(self, value: str):
        self.set("download/default_directory", value)
    
    @property
    def max_concurrent_downloads(self) -> int:
        return self.get("download/max_concurrent")
    
    @max_concurrent_downloads.setter
    def max_concurrent_downloads(self, value: int):
        self.set("download/max_concurrent", value)
    
    @property
    def default_quality(self) -> str:
        return self.get("video/default_quality")
    
    @default_quality.setter
    def default_quality(self, value: str):
        self.set("video/default_quality", value)
    
    @property
    def theme(self) -> str:
        return self.get("ui/theme")
    
    @theme.setter
    def theme(self, value: str):
        self.set("ui/theme", value)
    
    @property
    def language(self) -> str:
        return self.get("ui/language")
    
    @language.setter
    def language(self, value: str):
        self.set("ui/language", value)
    
    def add_recent_url(self, url: str) -> None:
        """Add URL to recent URLs list"""
        recent_urls = self.get("recent/urls", [])
        if url in recent_urls:
            recent_urls.remove(url)
        recent_urls.insert(0, url)
        
        # Limit the number of recent URLs
        max_recent = self.get("recent/max_recent")
        recent_urls = recent_urls[:max_recent]
        
        self.set("recent/urls", recent_urls)
    
    def get_recent_urls(self) -> List[str]:
        """Get list of recent URLs"""
        return self.get("recent/urls", [])
    
    def add_recent_download_dir(self, directory: str) -> None:
        """Add directory to recent download directories"""
        recent_dirs = self.get("recent/download_dirs", [])
        if directory in recent_dirs:
            recent_dirs.remove(directory)
        recent_dirs.insert(0, directory)
        
        # Limit the number of recent directories
        max_recent = self.get("recent/max_recent")
        recent_dirs = recent_dirs[:max_recent]
        
        self.set("recent/download_dirs", recent_dirs)
    
    def get_recent_download_dirs(self) -> List[str]:
        """Get list of recent download directories"""
        return self.get("recent/download_dirs", [])
    
    def clear_history(self) -> None:
        """Clear all history-related settings"""
        self.set("recent/urls", [])
        self.set("recent/download_dirs", [])
        self.set("recent/files", [])
    
    def get_quality_options(self) -> List[str]:
        """Get available quality options"""
        return [
            "Best Quality", "1080p", "720p", "480p", "360p", 
            "Audio Only (MP3)", "Audio Only (WAV)", "Audio Only (M4A)"
        ]
    
    def get_format_options(self) -> List[str]:
        """Get available format options"""
        return ["MP4", "WEBM", "MKV", "AVI", "MOV", "FLV"]
    
    def get_theme_options(self) -> List[str]:
        """Get available theme options"""
        return ["system", "light", "dark"]
    
    def get_language_options(self) -> List[str]:
        """Get available language options"""
        return ["en", "es", "fr", "de", "it", "pt", "ru", "zh", "ja"]
    
    def is_valid_setting(self, key: str, value: Any) -> bool:
        """Validate if a setting value is acceptable"""
        if key not in self.defaults:
            return False
        
        default_value = self.defaults[key]
        
        # Type checking
        if type(value) != type(default_value) and not isinstance(default_value, (QSize, QPoint)):
            return False
        
        # Specific validations
        if key == "download/max_concurrent":
            return 1 <= value <= 10
        elif key == "ui/theme":
            return value in self.get_theme_options()
        elif key == "ui/language":
            return value in self.get_language_options()
        elif key == "video/default_quality":
            return value in self.get_quality_options()
        
        return True

# Global settings instance
_app_settings = None

def get_settings() -> SettingsManager:
    """Get the global settings instance"""
    global _app_settings
    if _app_settings is None:
        _app_settings = SettingsManager()
    return _app_settings

