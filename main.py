import sys
import os
from pathlib import Path
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QSettings
from PySide6.QtGui import QIcon
from main_window import MainWindow

def main():
    # Setup application
    app = QApplication(sys.argv)
    app.setApplicationName("Video Downloader")
    app.setApplicationVersion("2.0.0")
    app.setOrganizationName("VideoDownloader")
    
    # Set window icon
    icon_path = Path(__file__).parent / "assets" / "icon.ico"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))
    
    # Create and show main window
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()