#!/usr/bin/env python3
"""
Video Downloader - Main Application Launcher
Checks dependencies and launches the application
"""

import os
import sys
import subprocess
import platform
from pathlib import Path
from settings import get_settings
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon
from main_window import MainWindow


def check_dependencies():
    """Check if all required dependencies are available"""
    missing_deps = []
    
    # Check Python packages
    try:
        import PySide6
    except ImportError:
        missing_deps.append("PySide6")
    
    try:
        import yt_dlp
    except ImportError:
        missing_deps.append("yt-dlp")
    
    try:
        import requests
    except ImportError:
        missing_deps.append("requests")
    
    # Check FFmpeg
    ffmpeg_found = False
    app_dir = Path(__file__).parent
    
    # Check local ffmpeg first
    if platform.system().lower() == "windows":
        local_ffmpeg = app_dir / "ffmpeg" / "ffmpeg.exe"
    else:
        local_ffmpeg = app_dir / "ffmpeg" / "ffmpeg"
    
    if local_ffmpeg.exists():
        ffmpeg_found = True
    else:
        # Check system ffmpeg
        try:
            result = subprocess.run(["ffmpeg", "-version"], capture_output=True)
            ffmpeg_found = (result.returncode == 0)
        except (subprocess.CalledProcessError, FileNotFoundError):
            ffmpeg_found = False
    
    if not ffmpeg_found:
        missing_deps.append("FFmpeg")
    
    return missing_deps

def setup_environment():
    """Set up environment variables for the application"""
    app_dir = Path(__file__).parent
    
    # Add local ffmpeg to PATH if it exists
    local_ffmpeg_dir = app_dir / "ffmpeg"
    if local_ffmpeg_dir.exists():
        os.environ["PATH"] = str(local_ffmpeg_dir) + os.pathsep + os.environ["PATH"]

def main():
    """Main application launcher"""
    print("🎬 Video Downloader - Starting...")
    
    # Check dependencies
    missing_deps = check_dependencies()
    
    if missing_deps:
        # Run installer
        try:
            subprocess.run([sys.executable, "installer.py"])
            # After installation, check dependencies again
            missing_deps = check_dependencies()
            if missing_deps:
                print(f"❌ Still missing: {', '.join(missing_deps)}")
                input("Press Enter to exit...")
                sys.exit(1)
        except Exception as e:
            print(f"❌ Failed to run installer: {e}")
            input("Press Enter to exit...")
            sys.exit(1)
        else:
            input("Press Enter to exit...")
            sys.exit(1)
    
    # Set up environment
    setup_environment()
    
    # Launch the main application
    try:

        app = QApplication(sys.argv)

        # Set app properties
        app.setApplicationName("Video Downloader")
        app.setApplicationVersion("2.0")

        # Set icon if available
        icon_path = Path(__file__).parent / "assets" / "icon.png"
        if icon_path.exists():
            app.setWindowIcon(QIcon(str(icon_path)))

        # Create and show window
        window = MainWindow()

        # Apply saved size
        settings = get_settings()
        window_size = settings.get("window/size")
        if window_size:
            window.resize(window_size)
        window.show()

        sys.exit(app.exec())

        
    except Exception as e:
        print(f"❌ Failed to start application: {e}")
        input("Press Enter to exit...")
        sys.exit(1)


if __name__ == "__main__":
    main()