import sys
import os
from pathlib import Path
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QSettings
from PySide6.QtGui import QIcon
from main_window import MainWindow
from settings import get_settings

def setup_application():
    """Setup application-wide settings and configuration"""
    app = QApplication(sys.argv)
    
    # Apply settings
    settings = get_settings()
    
    # Set application properties from settings
    app.setApplicationName("Video Downloader Pro")
    app.setApplicationVersion("2.0.0")
    app.setOrganizationName("VideoDownloader")
    app.setOrganizationDomain("videodownloader.example.com")
    
    # Set application style based on theme
    apply_theme(app, settings.theme)
    
    # Set window icon
    icon_path = Path(__file__).parent / "assets" / "icon.ico"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))
    
    return app

def apply_theme(app, theme_name):
    """Apply theme to the application"""
    if theme_name == "dark":
        app.setStyle("Fusion")
        # Set dark palette
        from PySide6.QtGui import QPalette, QColor
        palette = QPalette()
        palette.setColor(QPalette.Window, QColor(53, 53, 53))
        palette.setColor(QPalette.WindowText, Qt.white)
        palette.setColor(QPalette.Base, QColor(25, 25, 25))
        palette.setColor(QPalette.AlternateBase, QColor(53, 53, 53))
        palette.setColor(QPalette.ToolTipBase, Qt.white)
        palette.setColor(QPalette.ToolTipText, Qt.white)
        palette.setColor(QPalette.Text, Qt.white)
        palette.setColor(QPalette.Button, QColor(53, 53, 53))
        palette.setColor(QPalette.ButtonText, Qt.white)
        palette.setColor(QPalette.BrightText, Qt.red)
        palette.setColor(QPalette.Link, QColor(42, 130, 218))
        palette.setColor(QPalette.Highlight, QColor(42, 130, 218))
        palette.setColor(QPalette.HighlightedText, Qt.black)
        app.setPalette(palette)
    elif theme_name == "light":
        app.setStyle("Fusion")
        # Use default light palette
    else:  # system
        # Let the system handle the theme
        pass

def main():
    # Setup application
    app = setup_application()
    
    # Create and show main window
    window = MainWindow()
    
    # Apply saved window geometry
    settings = get_settings()
    window_size = settings.get("window/size")
    window_position = settings.get("window/position")
    is_maximized = settings.get("window/maximized", False)
    
    if window_size:
        window.resize(window_size)
    if window_position:
        window.move(window_position)
    if is_maximized:
        window.showMaximized()
    else:
        window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
