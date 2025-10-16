import os
import json
from pathlib import Path
from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                              QLineEdit, QPushButton, QComboBox, QProgressBar,
                              QLabel, QTextEdit, QGroupBox, QCheckBox, QSpinBox,
                              QFileDialog, QMessageBox, QTabWidget, QListWidget,
                              QListWidgetItem, QSplitter, QFrame, QSlider, QScrollArea)
from PySide6.QtCore import QThread, Signal, QSettings, Qt, QTimer
from PySide6.QtGui import QFont, QPalette, QColor, QDesktopServices
from download_manager import DownloadManager, DownloadTask
from utils import format_size, format_duration, validate_url
from settings import get_settings

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings_manager = get_settings()  # Initialize settings manager
        self.download_manager = DownloadManager()
        self.setup_ui()
        self.setup_connections()
        self.load_settings()
        
    def setup_ui(self):
        self.setWindowTitle("Video Downloader Pro")
        self.setMinimumSize(900, 700)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        layout = QVBoxLayout(central_widget)
        
        # Create tabs
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        
        # Download tab
        self.setup_download_tab()
        
        # Downloads history tab
        self.setup_history_tab()
        
        # Settings tab
        self.setup_settings_tab()
        
        # Status bar
        self.setup_status_bar()
        
    def setup_download_tab(self):
        download_tab = QWidget()
        layout = QVBoxLayout(download_tab)
        
        # URL input section
        url_group = QGroupBox("Video URL")
        url_layout = QVBoxLayout(url_group)
        
        url_input_layout = QHBoxLayout()
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Enter video URL (YouTube, Vimeo, Facebook, etc.)")
        self.paste_btn = QPushButton("Paste")
        self.clear_btn = QPushButton("Clear")
        url_input_layout.addWidget(self.url_input)
        url_input_layout.addWidget(self.paste_btn)
        url_input_layout.addWidget(self.clear_btn)
        url_layout.addLayout(url_input_layout)
        
        layout.addWidget(url_group)
        
        # Options section
        options_group = QGroupBox("Download Options")
        options_layout = QVBoxLayout(options_group)
        
        # Quality selection
        quality_layout = QHBoxLayout()
        quality_layout.addWidget(QLabel("Quality:"))
        self.quality_combo = QComboBox()
        self.quality_combo.addItems([
            "Best Quality", 
            "1080p", 
            "720p", 
            "480p", 
            "360p",
            "Audio Only (MP3)"
        ])
        quality_layout.addWidget(self.quality_combo)
        quality_layout.addStretch()
        
        # Format selection
        format_layout = QHBoxLayout()
        format_layout.addWidget(QLabel("Format:"))
        self.format_combo = QComboBox()
        self.format_combo.addItems(["MP4", "WEBM", "MKV", "AVI"])
        format_layout.addWidget(self.format_combo)
        format_layout.addStretch()
        
        options_layout.addLayout(quality_layout)
        options_layout.addLayout(format_layout)
        
        # Additional options
        self.audio_only_check = QCheckBox("Audio Only")
        self.subtitles_check = QCheckBox("Download Subtitles")
        self.thumbnail_check = QCheckBox("Download Thumbnail")
        
        options_layout.addWidget(self.audio_only_check)
        options_layout.addWidget(self.subtitles_check)
        options_layout.addWidget(self.thumbnail_check)
        
        layout.addWidget(options_group)
        
        # Download location
        location_group = QGroupBox("Download Location")
        location_layout = QHBoxLayout(location_group)
        
        self.location_input = QLineEdit()
        self.browse_btn = QPushButton("Browse")
        location_layout.addWidget(self.location_input)
        location_layout.addWidget(self.browse_btn)
        
        layout.addWidget(location_group)
        
        # Video info section
        self.info_group = QGroupBox("Video Information")
        self.info_layout = QVBoxLayout(self.info_group)
        self.video_info = QLabel("Enter a URL to see video information")
        self.video_info.setWordWrap(True)
        self.info_layout.addWidget(self.video_info)
        self.info_group.setVisible(False)
        
        layout.addWidget(self.info_group)
        
        # Progress section
        progress_group = QGroupBox("Download Progress")
        progress_layout = QVBoxLayout(progress_group)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        
        self.status_label = QLabel("Ready to download")
        self.details_label = QLabel("")
        
        progress_layout.addWidget(self.progress_bar)
        progress_layout.addWidget(self.status_label)
        progress_layout.addWidget(self.details_label)
        
        layout.addWidget(progress_group)
        
        # Control buttons
        button_layout = QHBoxLayout()
        self.download_btn = QPushButton("Start Download")
        self.download_btn.setEnabled(False)
        self.pause_btn = QPushButton("Pause")
        self.pause_btn.setEnabled(False)
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setEnabled(False)
        self.open_folder_btn = QPushButton("Open Download Folder")
        
        button_layout.addWidget(self.download_btn)
        button_layout.addWidget(self.pause_btn)
        button_layout.addWidget(self.cancel_btn)
        button_layout.addWidget(self.open_folder_btn)
        button_layout.addStretch()
        
        layout.addLayout(button_layout)
        layout.addStretch()
        
        self.tabs.addTab(download_tab, "Download")
        
    def setup_history_tab(self):
        history_tab = QWidget()
        layout = QVBoxLayout(history_tab)
        
        # History controls
        controls_layout = QHBoxLayout()
        self.clear_history_btn = QPushButton("Clear History")
        self.export_history_btn = QPushButton("Export History")
        controls_layout.addWidget(self.clear_history_btn)
        controls_layout.addWidget(self.export_history_btn)
        controls_layout.addStretch()
        
        layout.addLayout(controls_layout)
        
        # History list
        self.history_list = QListWidget()
        layout.addWidget(self.history_list)
        
        self.tabs.addTab(history_tab, "Download History")
        
    def setup_settings_tab(self):
        settings_tab = QWidget()
        layout = QVBoxLayout(settings_tab)
        
        # Create scroll area for settings
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)
        
        # Download settings
        download_group = QGroupBox("Download Settings")
        download_layout = QVBoxLayout(download_group)
        
        # Default download location
        default_location_layout = QHBoxLayout()
        default_location_layout.addWidget(QLabel("Default Download Folder:"))
        self.default_location_input = QLineEdit()
        self.default_browse_btn = QPushButton("Browse")
        default_location_layout.addWidget(self.default_location_input)
        default_location_layout.addWidget(self.default_browse_btn)
        
        # Concurrent downloads
        concurrent_layout = QHBoxLayout()
        concurrent_layout.addWidget(QLabel("Max Concurrent Downloads:"))
        self.concurrent_spin = QSpinBox()
        self.concurrent_spin.setRange(1, 10)
        concurrent_layout.addWidget(self.concurrent_spin)
        concurrent_layout.addStretch()
        
        # Auto-start downloads
        self.auto_start_check = QCheckBox("Auto-start downloads when added")
        self.remove_incomplete_check = QCheckBox("Remove incomplete downloads on cancel")
        
        download_layout.addLayout(default_location_layout)
        download_layout.addLayout(concurrent_layout)
        download_layout.addWidget(self.auto_start_check)
        download_layout.addWidget(self.remove_incomplete_check)
        
        # Video settings
        video_group = QGroupBox("Video Settings")
        video_layout = QVBoxLayout(video_group)
        
        # Default quality
        quality_layout = QHBoxLayout()
        quality_layout.addWidget(QLabel("Default Quality:"))
        self.quality_combo_settings = QComboBox()
        self.quality_combo_settings.addItems(self.settings_manager.get_quality_options())
        quality_layout.addWidget(self.quality_combo_settings)
        
        # Default format
        format_layout = QHBoxLayout()
        format_layout.addWidget(QLabel("Default Format:"))
        self.format_combo_settings = QComboBox()
        self.format_combo_settings.addItems(self.settings_manager.get_format_options())
        format_layout.addWidget(self.format_combo_settings)
        
        video_layout.addLayout(quality_layout)
        video_layout.addLayout(format_layout)
        
        # Audio settings
        audio_group = QGroupBox("Audio Settings")
        audio_layout = QVBoxLayout(audio_group)
        
        self.audio_only_default = QCheckBox("Default to audio-only downloads")
        self.download_subtitles_default = QCheckBox("Download subtitles by default")
        self.download_thumbnail_default = QCheckBox("Download thumbnails by default")
        
        audio_layout.addWidget(self.audio_only_default)
        audio_layout.addWidget(self.download_subtitles_default)
        audio_layout.addWidget(self.download_thumbnail_default)
        
        # Application settings
        app_group = QGroupBox("Application Settings")
        app_layout = QVBoxLayout(app_group)
        
        # Theme selection
        theme_layout = QHBoxLayout()
        theme_layout.addWidget(QLabel("Theme:"))
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(self.settings_manager.get_theme_options())
        theme_layout.addWidget(self.theme_combo)
        
        # Language selection
        language_layout = QHBoxLayout()
        language_layout.addWidget(QLabel("Language:"))
        self.language_combo = QComboBox()
        self.language_combo.addItems(self.settings_manager.get_language_options())
        language_layout.addWidget(self.language_combo)
        
        self.start_minimized_check = QCheckBox("Start Minimized")
        self.minimize_to_tray_check = QCheckBox("Minimize to System Tray")
        self.auto_update_check = QCheckBox("Check for Updates Automatically")
        self.show_notifications_check = QCheckBox("Show Desktop Notifications")
        
        app_layout.addLayout(theme_layout)
        app_layout.addLayout(language_layout)
        app_layout.addWidget(self.start_minimized_check)
        app_layout.addWidget(self.minimize_to_tray_check)
        app_layout.addWidget(self.auto_update_check)
        app_layout.addWidget(self.show_notifications_check)
        
        # Add all groups to scroll layout
        scroll_layout.addWidget(download_group)
        scroll_layout.addWidget(video_group)
        scroll_layout.addWidget(audio_group)
        scroll_layout.addWidget(app_group)
        scroll_layout.addStretch()
        
        scroll.setWidget(scroll_content)
        layout.addWidget(scroll)
        
        # Control buttons
        button_layout = QHBoxLayout()
        self.save_settings_btn = QPushButton("Save Settings")
        self.reset_settings_btn = QPushButton("Reset to Defaults")
        self.export_settings_btn = QPushButton("Export Settings")
        self.import_settings_btn = QPushButton("Import Settings")
        
        button_layout.addWidget(self.save_settings_btn)
        button_layout.addWidget(self.reset_settings_btn)
        button_layout.addWidget(self.export_settings_btn)
        button_layout.addWidget(self.import_settings_btn)
        button_layout.addStretch()
        
        layout.addLayout(button_layout)
        
        self.tabs.addTab(settings_tab, "Settings")
        
    def setup_status_bar(self):
        self.statusBar().showMessage("Ready")
        
    def setup_connections(self):
        # URL input
        self.url_input.textChanged.connect(self.on_url_changed)
        self.paste_btn.clicked.connect(self.paste_url)
        self.clear_btn.clicked.connect(self.clear_url)
        
        # Download controls
        self.download_btn.clicked.connect(self.start_download)
        self.pause_btn.clicked.connect(self.toggle_pause)
        self.cancel_btn.clicked.connect(self.cancel_download)
        self.browse_btn.clicked.connect(self.browse_download_location)
        self.open_folder_btn.clicked.connect(self.open_download_folder)
        
        # Settings
        self.default_browse_btn.clicked.connect(self.browse_default_location)
        self.save_settings_btn.clicked.connect(self.save_settings)
        self.reset_settings_btn.clicked.connect(self.reset_settings)
        self.export_settings_btn.clicked.connect(self.export_settings)
        self.import_settings_btn.clicked.connect(self.import_settings)
        
        # History
        self.clear_history_btn.clicked.connect(self.clear_history)
        self.export_history_btn.clicked.connect(self.export_history)
        
        # Download manager signals
        self.download_manager.progress_signal.connect(self.on_download_progress)
        self.download_manager.status_signal.connect(self.on_download_status)
        self.download_manager.info_signal.connect(self.on_video_info)
        self.download_manager.finished_signal.connect(self.on_download_finished)
        self.download_manager.error_signal.connect(self.on_download_error)
        
    def on_url_changed(self, text):
        is_valid = validate_url(text)
        self.download_btn.setEnabled(is_valid)
        
        if is_valid:
            # Get video info
            self.download_manager.get_video_info(text)
            
    def paste_url(self):
        from PySide6.QtWidgets import QApplication
        clipboard = QApplication.clipboard()
        self.url_input.setText(clipboard.text())
        
    def clear_url(self):
        self.url_input.clear()
        self.info_group.setVisible(False)
        
    def start_download(self):
        url = self.url_input.text()
        if not url:
            return
            
        download_dir = self.location_input.text() or self.default_location_input.text()
        if not download_dir:
            QMessageBox.warning(self, "Error", "Please select a download location")
            return
            
        # Create download task
        task = DownloadTask(
            url=url,
            download_dir=download_dir,
            quality=self.quality_combo.currentText(),
            format=self.format_combo.currentText(),
            audio_only=self.audio_only_check.isChecked(),
            download_subtitles=self.subtitles_check.isChecked(),
            download_thumbnail=self.thumbnail_check.isChecked()
        )
        
        # Start download
        self.download_manager.start_download(task)
        
        # Update UI
        self.download_btn.setEnabled(False)
        self.pause_btn.setEnabled(True)
        self.cancel_btn.setEnabled(True)
        self.progress_bar.setVisible(True)
        
    def toggle_pause(self):
        if self.download_manager.is_paused():
            self.download_manager.resume_download()
            self.pause_btn.setText("Pause")
        else:
            self.download_manager.pause_download()
            self.pause_btn.setText("Resume")
            
    def cancel_download(self):
        self.download_manager.cancel_download()
        self.reset_ui()
        
    def browse_download_location(self):
        directory = QFileDialog.getExistingDirectory(self, "Select Download Directory")
        if directory:
            self.location_input.setText(directory)
            
    def browse_default_location(self):
        directory = QFileDialog.getExistingDirectory(self, "Select Default Download Directory")
        if directory:
            self.default_location_input.setText(directory)
            
    def open_download_folder(self):
        download_dir = self.location_input.text() or self.default_location_input.text()
        if download_dir and os.path.exists(download_dir):
            QDesktopServices.openUrl(f"file:///{download_dir}")
            
    def on_download_progress(self, progress, speed, eta):
        self.progress_bar.setValue(int(progress))
        self.details_label.setText(f"Speed: {speed} | ETA: {eta}")
        
    def on_download_status(self, status):
        self.status_label.setText(status)
        self.statusBar().showMessage(status)
        
    def on_video_info(self, info):
        if info:
            title = info.get('title', 'Unknown')
            duration = info.get('duration', 0)
            filesize = info.get('filesize', 0)
            
            info_text = f"""
            <b>Title:</b> {title}<br/>
            <b>Duration:</b> {format_duration(duration)}<br/>
            <b>Size:</b> {format_size(filesize)}<br/>
            <b>Platform:</b> {info.get('extractor', 'Unknown')}
            """
            self.video_info.setText(info_text)
            self.info_group.setVisible(True)
            
    def on_download_finished(self, filepath):
        QMessageBox.information(self, "Success", f"Download completed!\n{filepath}")
        self.reset_ui()
        self.add_to_history(filepath)
        
    def on_download_error(self, error):
        QMessageBox.critical(self, "Error", f"Download failed:\n{error}")
        self.reset_ui()
        
    def reset_ui(self):
        self.download_btn.setEnabled(True)
        self.pause_btn.setEnabled(False)
        self.cancel_btn.setEnabled(False)
        self.pause_btn.setText("Pause")
        self.progress_bar.setVisible(False)
        self.status_label.setText("Ready to download")
        self.details_label.setText("")
        
    def add_to_history(self, filepath):
        item = QListWidgetItem(f"{os.path.basename(filepath)} - {Path(filepath).parent}")
        self.history_list.addItem(item)
        
    def clear_history(self):
        self.history_list.clear()
        
    def export_history(self):
        filename, _ = QFileDialog.getSaveFileName(self, "Export History", "", "JSON Files (*.json)")
        if filename:
            history = [self.history_list.item(i).text() for i in range(self.history_list.count())]
            with open(filename, 'w') as f:
                json.dump(history, f, indent=2)
                
    def load_settings(self):
        """Load settings into UI"""
        # Download settings
        self.default_location_input.setText(self.settings_manager.download_directory)
        self.concurrent_spin.setValue(self.settings_manager.max_concurrent_downloads)
        self.auto_start_check.setChecked(self.settings_manager.get("download/auto_start", False))
        self.remove_incomplete_check.setChecked(self.settings_manager.get("download/remove_incomplete", True))
        
        # Video settings
        self.quality_combo_settings.setCurrentText(self.settings_manager.default_quality)
        self.format_combo_settings.setCurrentText(self.settings_manager.get("video/default_format", "MP4"))
        
        # Audio settings
        self.audio_only_default.setChecked(self.settings_manager.get("video/audio_only", False))
        self.download_subtitles_default.setChecked(self.settings_manager.get("video/download_subtitles", False))
        self.download_thumbnail_default.setChecked(self.settings_manager.get("video/download_thumbnail", True))
        
        # Application settings
        self.theme_combo.setCurrentText(self.settings_manager.theme)
        self.language_combo.setCurrentText(self.settings_manager.language)
        self.start_minimized_check.setChecked(self.settings_manager.get("behavior/start_minimized", False))
        self.minimize_to_tray_check.setChecked(self.settings_manager.get("behavior/minimize_to_tray", True))
        self.auto_update_check.setChecked(self.settings_manager.get("behavior/auto_update_check", True))
        self.show_notifications_check.setChecked(self.settings_manager.get("behavior/show_notifications", True))
        
        # Set current download location
        self.location_input.setText(self.settings_manager.download_directory)
        
    def save_settings(self):
        """Save settings from UI"""
        # Download settings
        self.settings_manager.download_directory = self.default_location_input.text()
        self.settings_manager.max_concurrent_downloads = self.concurrent_spin.value()
        self.settings_manager.set("download/auto_start", self.auto_start_check.isChecked())
        self.settings_manager.set("download/remove_incomplete", self.remove_incomplete_check.isChecked())
        
        # Video settings
        self.settings_manager.default_quality = self.quality_combo_settings.currentText()
        self.settings_manager.set("video/default_format", self.format_combo_settings.currentText())
        
        # Audio settings
        self.settings_manager.set("video/audio_only", self.audio_only_default.isChecked())
        self.settings_manager.set("video/download_subtitles", self.download_subtitles_default.isChecked())
        self.settings_manager.set("video/download_thumbnail", self.download_thumbnail_default.isChecked())
        
        # Application settings
        self.settings_manager.theme = self.theme_combo.currentText()
        self.settings_manager.language = self.language_combo.currentText()
        self.settings_manager.set("behavior/start_minimized", self.start_minimized_check.isChecked())
        self.settings_manager.set("behavior/minimize_to_tray", self.minimize_to_tray_check.isChecked())
        self.settings_manager.set("behavior/auto_update_check", self.auto_update_check.isChecked())
        self.settings_manager.set("behavior/show_notifications", self.show_notifications_check.isChecked())
        
        self.settings_manager.sync()
        QMessageBox.information(self, "Success", "Settings saved successfully!")
        
    def reset_settings(self):
        """Reset all settings to defaults"""
        reply = QMessageBox.question(
            self, "Confirm Reset",
            "Are you sure you want to reset all settings to defaults?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.settings_manager.reset()
            self.load_settings()  # Reload UI with default values
            QMessageBox.information(self, "Success", "Settings reset to defaults!")
            
    def export_settings(self):
        """Export settings to file"""
        filename, _ = QFileDialog.getSaveFileName(
            self, "Export Settings", "", "JSON Files (*.json)"
        )
        if filename:
            if self.settings_manager.export_settings(filename):
                QMessageBox.information(self, "Success", f"Settings exported to {filename}")
            else:
                QMessageBox.critical(self, "Error", "Failed to export settings")
                
    def import_settings(self):
        """Import settings from file"""
        filename, _ = QFileDialog.getOpenFileName(
            self, "Import Settings", "", "JSON Files (*.json)"
        )
        if filename:
            if self.settings_manager.import_settings(filename):
                self.load_settings()  # Reload UI with imported values
                QMessageBox.information(self, "Success", f"Settings imported from {filename}")
            else:
                QMessageBox.critical(self, "Error", "Failed to import settings")
        
    def closeEvent(self, event):
        if self.download_manager.is_downloading():
            reply = QMessageBox.question(
                self, "Confirm Exit",
                "A download is in progress. Are you sure you want to exit?",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.No:
                event.ignore()
                return
                
        # Save window geometry
        self.settings_manager.set("window/size", self.size())
        self.settings_manager.set("window/position", self.pos())
        self.settings_manager.set("window/maximized", self.isMaximized())
        
        self.download_manager.stop_all()
        self.settings_manager.sync()
        event.accept()
    