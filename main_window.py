import os
import json
import uuid
from pathlib import Path
from datetime import datetime
from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                              QLineEdit, QPushButton, QComboBox, QProgressBar,
                              QLabel, QMenu, QMessageBox,
                              QListWidget, QListWidgetItem, QFileDialog, QFrame, QCheckBox, QDialog)
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QAction, QPixmap
from download_manager import DownloadManager, DownloadTask
from utils import format_size, format_duration, validate_url
from settings import get_settings
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkRequest


class AboutDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("About Video Downloader")
        self.setFixedSize(400, 300)
        self.setup_ui()
        
    def setup_ui(self):
        layout = QVBoxLayout(self)
        
        # Title
        title_label = QLabel("Video Downloader")
        title_label.setStyleSheet("font-size: 18px; font-weight: bold; margin: 10px;")
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # Version
        version_label = QLabel("Version 1.0")
        version_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(version_label)
        
        # Developer info
        dev_info = QLabel(
            "Developer: Addai\n\n"
            "Location: Ghana\n\n"
            "Support me by donating via MTN Mobile Money:\n"
            "0599784780"
        )
        dev_info.setWordWrap(True)
        dev_info.setStyleSheet("margin: 10px; font-size: 14px;")
        dev_info.setAlignment(Qt.AlignCenter)
        layout.addWidget(dev_info)
        
        # Frameworks used
        frameworks_label = QLabel(
            "Built with:\n"
            "PySide6 - GUI Qt for Python\n"
            "yt-dlp - Online video downloader\n"
            "FFmpeg - Media processing software"
        )
        frameworks_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(frameworks_label)
        
        # Close button
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.close)
        layout.addWidget(close_btn)

class DownloadItemWidget(QWidget):
    def __init__(self, task_id, url, parent=None):
        super().__init__(parent)
        self.task_id = task_id
        self.url = url
        self.retry_count = 0
        self.max_retries = 3
        self.is_completed = False
        self.filepath = None
        self.file_size = "Unknown"
        self.setup_ui()
        
    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        
        # Top row: URL and status
        top_layout = QHBoxLayout()
        
        # Short URL for display
        short_url = self.url
        if len(short_url) > 60:
            short_url = short_url[:57] + "..."
            
        self.url_label = QLabel(short_url)
        self.url_label.setToolTip(self.url)
        
        self.status_label = QLabel("Preparing...")
        
        top_layout.addWidget(self.url_label)
        top_layout.addStretch()
        top_layout.addWidget(self.status_label)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        
        # Bottom row: Details and buttons
        bottom_layout = QHBoxLayout()
        
        self.details_label = QLabel("Size: Unknown")
        self.speed_label = QLabel("")
        self.eta_label = QLabel("")
        
        self.retry_btn = QPushButton("Retry")
        self.retry_btn.setVisible(False)
        self.retry_btn.clicked.connect(self.on_retry_clicked)
        
        self.open_btn = QPushButton("Open")
        self.open_btn.setVisible(False)
        self.open_btn.clicked.connect(self.on_open_clicked)
        
        bottom_layout.addWidget(self.details_label)
        bottom_layout.addStretch()
        bottom_layout.addWidget(self.speed_label)
        bottom_layout.addWidget(self.eta_label)
        bottom_layout.addWidget(self.retry_btn)
        bottom_layout.addWidget(self.open_btn)
        
        layout.addLayout(top_layout)
        layout.addWidget(self.progress_bar)
        layout.addLayout(bottom_layout)
        
    def update_progress(self, progress, speed, eta, size_info=""):
        self.progress_bar.setValue(int(progress))
        
        # Clean up speed and ETA strings by removing ANSI codes
        clean_speed = self.clean_ansi_codes(speed) if speed else ""
        clean_eta = self.clean_ansi_codes(eta) if eta else ""
        
        self.speed_label.setText(f"Speed: {clean_speed}" if clean_speed else "")
        self.eta_label.setText(f"ETA: {clean_eta}" if clean_eta else "")
        
        # Update size info if provided
        if size_info:
            self.details_label.setText(f"Size: {size_info}")
        
    def clean_ansi_codes(self, text):
        """Remove ANSI escape codes from text"""
        import re
        ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')
        return ansi_escape.sub('', text)
        
    def update_status(self, status):
        # Clean ANSI codes from status
        clean_status = self.clean_ansi_codes(status)
        self.status_label.setText(clean_status)
        
    def mark_completed(self, filepath, file_size=""):
        """Mark download as completed"""
        self.is_completed = True
        self.filepath = filepath
        
        if file_size:
            self.file_size = file_size
            self.details_label.setText(f"Size: {file_size}")
        
        self.status_label.setText("Completed")
        self.progress_bar.setValue(100)
        self.speed_label.setText("")
        self.eta_label.setText("")
        self.open_btn.setVisible(True)
        
    def show_error(self, error_message):
        """Show error state with retry button"""
        self.status_label.setText(f"Failed: {error_message}")
        self.progress_bar.setValue(0)
        self.retry_btn.setVisible(True)
        self.retry_count += 1
        
        if self.retry_count >= self.max_retries:
            self.retry_btn.setEnabled(False)
            self.retry_btn.setText("Max Retries")
        
    def hide_error(self):
        """Hide error state"""
        self.retry_btn.setVisible(False)
        self.retry_count = 0
        
    def on_retry_clicked(self):
        """Handle retry button click"""
        self.hide_error()
        self.status_label.setText("Retrying...")
        self.progress_bar.setValue(0)
        # Emit signal to parent to retry download
        if hasattr(self.parent(), 'retry_download'):
            self.parent().retry_download(self.task_id, self.url)
            
    def on_open_clicked(self):
        """Handle open button click"""
        if self.filepath and os.path.exists(self.filepath):
            file_url = QUrl.fromLocalFile(self.filepath)
            QDesktopServices.openUrl(file_url)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings_manager = get_settings()
        self.download_manager = DownloadManager()
        self.active_downloads = {}
        self.completed_downloads = {}  # Store completed downloads
        self.setup_ui()
        self.setup_connections()
        self.load_settings()
        self.network_manager = QNetworkAccessManager()
        self.network_manager.finished.connect(self.on_thumbnail_downloaded)

        
    def setup_ui(self):
        self.setWindowTitle("Video Downloader")
        self.setMinimumSize(800, 600)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)
        
        # Create two-column layout for options and location
        options_location_layout = QHBoxLayout()
        
        # Download Options group (left column)
        options_frame = QFrame()
        options_frame.setFrameStyle(QFrame.Box)
        options_layout = QVBoxLayout(options_frame)
        options_layout.setContentsMargins(4, 4, 4, 4)
        
        options_label = QLabel("Download Options")
        options_layout.addWidget(options_label)
        
        quality_format_layout = QHBoxLayout()
        
        quality_format_layout.addWidget(QLabel("Quality:"))
        self.quality_combo = QComboBox()
        self.quality_combo.addItems(["Best", "1080p", "720p", "480p", "Audio Only"])
        
        quality_format_layout.addWidget(QLabel("Format:"))
        self.format_combo = QComboBox()
        self.format_combo.addItems(["MP4", "WEBM", "MKV", "AVI", "MOV", "MP3", "M4A", "WAV"])
        
        self.subtitles_check = QCheckBox("Subtitles")
        
        quality_format_layout.addWidget(self.quality_combo)
        quality_format_layout.addWidget(self.format_combo)
        quality_format_layout.addWidget(self.subtitles_check)
        quality_format_layout.addStretch()
        
        options_layout.addLayout(quality_format_layout)
        
        # Download Location group (right column)
        location_frame = QFrame()
        location_frame.setFrameStyle(QFrame.Box)
        location_layout = QVBoxLayout(location_frame)
        location_layout.setContentsMargins(4, 4, 4, 4)
        
        location_label = QLabel("Download Location")
        location_layout.addWidget(location_label)
        
        location_input_layout = QHBoxLayout()
        self.location_input = QLineEdit()
        
        self.browse_btn = QPushButton("Browse")
        
        location_input_layout.addWidget(self.location_input)
        location_input_layout.addWidget(self.browse_btn)
        location_layout.addLayout(location_input_layout)
        
        # Add both frames to the horizontal layout
        options_location_layout.addWidget(options_frame)
        options_location_layout.addWidget(location_frame)
        
        app_name_label = QLabel("Video Downloader") 
        header_txt = QLabel("Enter the video URL below and click Download to start.")
        app_name_label.setStyleSheet("font-size: 24px; font-weight: bold;")
        header_txt.setStyleSheet("font-size: 14px;")
        header_txt.setWordWrap(True)
        app_name_label.setAlignment(Qt.AlignCenter)
        header_txt.setAlignment(Qt.AlignCenter)
        layout.addWidget(app_name_label)
        layout.addWidget(header_txt)
        about = AboutDialog(self)
        about_btn = QPushButton("About")
        about_btn.clicked.connect(about.exec)
        layout.addWidget(about_btn, alignment=Qt.AlignRight)
        layout.addLayout(options_location_layout)
        
        # URL section
        url_frame = QFrame()
        url_frame.setFrameStyle(QFrame.Box)
        url_layout = QVBoxLayout(url_frame)
        url_layout.setContentsMargins(4, 4, 4, 4)
        
        url_label = QLabel("Video URL")
        url_layout.addWidget(url_label)
        
        url_input_layout = QHBoxLayout()
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Paste YouTube, Vimeo, or other video URL here...")
        
        self.paste_btn = QPushButton("Paste")
        self.paste_btn.setToolTip("Paste URL")
        
        self.download_btn = QPushButton("Download")
        self.download_btn.setEnabled(False)
        
        url_input_layout.addWidget(self.url_input)
        url_input_layout.addWidget(self.paste_btn)
        url_input_layout.addWidget(self.download_btn)
        url_layout.addLayout(url_input_layout)
        
        layout.addWidget(url_frame)
        
        # Video info with thumbnail
        self.info_frame = QFrame()
        self.info_frame.setFrameStyle(QFrame.Box)
        self.info_layout = QHBoxLayout(self.info_frame)
        self.info_layout.setContentsMargins(4, 4, 4, 4)
        
        # Thumbnail placeholder
        self.thumbnail_label = QLabel()
        self.thumbnail_label.setFixedSize(120, 90)
        self.thumbnail_label.setStyleSheet("border: 1px solid #ccc; background-color: #f0f0f0;")
        self.thumbnail_label.setAlignment(Qt.AlignCenter)
        self.thumbnail_label.setText("No thumbnail")
        
        # Video info text
        self.video_info = QLabel("Enter a valid URL to see video information")
        self.video_info.setWordWrap(True)
        
        self.info_layout.addWidget(self.thumbnail_label)
        self.info_layout.addWidget(self.video_info)
        self.info_frame.setVisible(False)
        
        layout.addWidget(self.info_frame)
        
        # Active downloads section
        downloads_frame = QFrame()
        downloads_frame.setFrameStyle(QFrame.Box)
        downloads_layout = QVBoxLayout(downloads_frame)
        downloads_layout.setContentsMargins(4, 4, 4, 4)
        
        downloads_header = QHBoxLayout()
        downloads_label = QLabel("Active Downloads")
        self.downloads_count_label = QLabel("0 active, 0 completed")
        
        downloads_header.addWidget(downloads_label)
        downloads_header.addStretch()
        downloads_header.addWidget(self.downloads_count_label)
        downloads_layout.addLayout(downloads_header)
        
        self.downloads_list = QListWidget()
        self.downloads_list.setMaximumHeight(300)
        self.downloads_list.setContextMenuPolicy(Qt.CustomContextMenu)
        downloads_layout.addWidget(self.downloads_list)
        
        layout.addWidget(downloads_frame)
        
        # Control buttons
        button_layout = QHBoxLayout()
        
        self.pause_btn = QPushButton("Pause All")
        self.pause_btn.setEnabled(False)
        
        self.cancel_btn = QPushButton("Cancel All")
        self.cancel_btn.setEnabled(False)
        
        self.open_folder_btn = QPushButton("Open Folder")
        
        self.about_btn = QPushButton("About")
        
        button_layout.addWidget(self.pause_btn)
        button_layout.addWidget(self.cancel_btn)
        button_layout.addWidget(self.open_folder_btn)
        button_layout.addStretch()
        button_layout.addWidget(self.about_btn)
        
        layout.addLayout(button_layout)
        layout.addStretch()
        
    def setup_connections(self):
        self.url_input.textChanged.connect(self.on_url_changed)
        self.url_input.returnPressed.connect(self.start_download_auto)
        self.paste_btn.clicked.connect(self.paste_url)
        self.download_btn.clicked.connect(self.start_download_auto)
        
        self.pause_btn.clicked.connect(self.toggle_pause_all)
        self.cancel_btn.clicked.connect(self.cancel_all_downloads)
        self.browse_btn.clicked.connect(self.browse_download_location)
        self.open_folder_btn.clicked.connect(self.open_download_folder)
        self.about_btn.clicked.connect(self.show_about_dialog)
        
        self.quality_combo.currentTextChanged.connect(self.on_quality_changed)
        
        self.downloads_list.customContextMenuRequested.connect(self.show_downloads_context_menu)
        self.downloads_list.doubleClicked.connect(self.on_download_double_click)
        
        self.download_manager.progress_signal.connect(self.on_download_progress)
        self.download_manager.status_signal.connect(self.on_download_status)
        self.download_manager.info_signal.connect(self.on_video_info)
        self.download_manager.finished_signal.connect(self.on_download_finished)
        self.download_manager.error_signal.connect(self.on_download_error)
        
    def show_about_dialog(self):
        dialog = AboutDialog(self)
        dialog.exec()
        
    def on_quality_changed(self, quality):
        if quality == "Audio Only":
            self.format_combo.clear()
            self.format_combo.addItems(["MP3", "M4A", "WAV", "AAC", "OGG"])
        else:
            self.format_combo.clear()
            self.format_combo.addItems(["MP4", "WEBM", "MKV", "AVI", "MOV", "FLV"])
        
    def on_url_changed(self, text):
        is_valid = validate_url(text)
        self.download_btn.setEnabled(is_valid)
        
        if is_valid:
            self.download_manager.get_video_info(text)
        else:
            self.info_frame.setVisible(False)
            
    def paste_url(self):
        from PySide6.QtWidgets import QApplication
        clipboard = QApplication.clipboard()
        self.url_input.setText(clipboard.text())
        
    def start_download_auto(self):
        """Start download when Download button is clicked or Enter is pressed"""
        url = self.url_input.text().strip()
        if not url:
            return
            
        self._start_download_task(url)
        self.url_input.clear()
        
    def _start_download_task(self, url):
        download_dir = self.location_input.text() or self.settings_manager.download_directory
        if not download_dir:
            QMessageBox.warning(self, "Error", "Please select download location")
            return
            
        quality = self.quality_combo.currentText()
        audio_only = quality == "Audio Only"
        
        task = DownloadTask(
            url=url,
            download_dir=download_dir,
            quality=quality,
            format=self.format_combo.currentText(),
            audio_only=audio_only,
            download_subtitles=self.subtitles_check.isChecked(),
            download_thumbnail=True,
            task_id=str(uuid.uuid4())
        )
        
        try:
            task_id = self.download_manager.start_download(task)
            self.add_download_item(task_id, url)
            self.update_controls()
            
        except Exception as e:
            QMessageBox.warning(self, "Download Limit", str(e))
            
    def retry_download(self, task_id, url):
        """Retry a failed download"""
        self._start_download_task(url)
            
    def add_download_item(self, task_id, url):
        item_widget = DownloadItemWidget(task_id, url, self)
        list_item = QListWidgetItem()
        list_item.setSizeHint(item_widget.sizeHint())
        
        # Insert at top (most recent first)
        self.downloads_list.insertItem(0, list_item)
        self.downloads_list.setItemWidget(list_item, item_widget)
        
        self.active_downloads[task_id] = {
            'widget': item_widget,
            'list_item': list_item,
            'url': url
        }
        
        self.update_downloads_count()
        
    def move_download_to_completed(self, task_id, filepath):
        """Move download from active to completed state"""
        if task_id in self.active_downloads:
            item_data = self.active_downloads[task_id]
            item_widget = item_data['widget']
            
            # Get file size for display
            file_size = ""
            if os.path.exists(filepath):
                size_bytes = os.path.getsize(filepath)
                file_size = format_size(size_bytes)
            
            # Mark as completed
            item_widget.mark_completed(filepath, file_size)
            
            # Store in completed downloads
            self.completed_downloads[task_id] = item_data
            del self.active_downloads[task_id]
            
            self.update_downloads_count()
        
    def on_download_progress(self, task_id, progress, speed, eta):
        if task_id in self.active_downloads:
            item_widget = self.active_downloads[task_id]['widget']
            
            # Extract size information from progress data if available
            size_info = ""
            if hasattr(self.download_manager, 'get_download_size_info'):
                size_info = self.download_manager.get_download_size_info(task_id)
            
            item_widget.update_progress(progress, speed, eta, size_info)
        
    def on_download_status(self, task_id, status):
        if task_id in self.active_downloads:
            item_widget = self.active_downloads[task_id]['widget']
            item_widget.update_status(status)
        
    def on_video_info(self, url, info):
        if info:
            title = info.get('title', 'Unknown')
            duration = info.get('duration', 0)
            filesize = info.get('filesize', 0)
            uploader = info.get('uploader', 'Unknown')
            
            # Get the best available thumbnail
            thumbnail = info.get('thumbnail', '')
            # Try to get higher quality thumbnails if available
            thumbnails = info.get('thumbnails', [])
            if thumbnails:
                # Get the highest resolution thumbnail
                best_thumbnail = max(thumbnails, key=lambda x: x.get('width', 0) * x.get('height', 0))
                thumbnail = best_thumbnail.get('url', thumbnail)
            
            info_text = f"""
            <b>Title:</b> {title}<br>
            <b>Duration:</b> {format_duration(duration)}<br>
            <b>Size:</b> {format_size(filesize)}<br>
            <b>Uploader:</b> {uploader}
            """
            self.video_info.setText(info_text)
            
            # Load thumbnail if available
            if thumbnail:
                self.load_thumbnail_qt(thumbnail)
            else:
                self.thumbnail_label.setText("No thumbnail")
                self.thumbnail_label.setStyleSheet("border: 1px solid #ccc; background-color: #f0f0f0;")
                self.thumbnail_label.setAlignment(Qt.AlignCenter)
                
            self.info_frame.setVisible(True)    
                    
    def load_thumbnail_qt(self, thumbnail_url):
        """Download and display thumbnail using QNetworkAccessManager"""
        try:
            # Validate URL
            if not thumbnail_url or not thumbnail_url.startswith(('http://', 'https://')):
                self.thumbnail_label.setText("Invalid URL")
                self.thumbnail_label.setStyleSheet("border: 1px solid #ccc; background-color: #f0f0f0;")
                return
                
            self.thumbnail_label.setText("Loading...")
            self.thumbnail_label.setStyleSheet("border: 1px solid #ccc; background-color: #f0f0f0;")
            request = QNetworkRequest(QUrl(thumbnail_url))
            # Set a timeout
            request.setTransferTimeout(10000)  # 10 seconds
            self.network_manager.get(request)
        except Exception as e:
            print(f"Failed to start thumbnail download: {e}")
            self.thumbnail_label.setText("Load failed")
            self.thumbnail_label.setStyleSheet("border: 1px solid #ccc; background-color: #f0f0f0;")
            
            
    def on_thumbnail_downloaded(self, reply):
        """Handle thumbnail download completion"""
        try:
            if reply.error():
                self.thumbnail_label.setText("Load failed")
                self.thumbnail_label.setStyleSheet("border: 1px solid #ccc; background-color: #f0f0f0;")
                return
                
            # Read the image data
            data = reply.readAll()
            pixmap = QPixmap()
            pixmap.loadFromData(data)
            
            if not pixmap.isNull():
                # Scale pixmap to fit the label while maintaining aspect ratio
                scaled_pixmap = pixmap.scaled(
                    self.thumbnail_label.width(),
                    self.thumbnail_label.height(),
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation
                )
                self.thumbnail_label.setPixmap(scaled_pixmap)
                self.thumbnail_label.setStyleSheet("border: 1px solid #ccc;")
            else:
                self.thumbnail_label.setText("Invalid thumbnail")
                self.thumbnail_label.setStyleSheet("border: 1px solid #ccc; background-color: #f0f0f0;")
                
        except Exception as e:
            print(f"Failed to process thumbnail: {e}")
            self.thumbnail_label.setText("Process failed")
            self.thumbnail_label.setStyleSheet("border: 1px solid #ccc; background-color: #f0f0f0;")
        finally:
            reply.deleteLater()

    def on_download_finished(self, task_id, filepath):
        # Ensure we have the correct file path and it exists
        if filepath and os.path.exists(filepath):
            self.move_download_to_completed(task_id, filepath)
            self.update_controls()
        else:
            # Find the downloaded file
            download_dir = self.location_input.text() or self.settings_manager.download_directory
            if download_dir and os.path.exists(download_dir):
                # Look for recently created video files
                video_extensions = ['.mp4', '.webm', '.mkv', '.avi', '.mov', '.flv', '.m4a', '.mp3', '.wav']
                video_files = []
                
                for ext in video_extensions:
                    video_files.extend(Path(download_dir).glob(f"*{ext}"))
                
                if video_files:
                    # Get the most recently modified file
                    latest_file = max(video_files, key=lambda x: x.stat().st_mtime)
                    actual_filepath = str(latest_file)
                    self.move_download_to_completed(task_id, actual_filepath)
                    self.update_controls()
                else:
                    # If no video files found, show error
                    if task_id in self.active_downloads:
                        item_widget = self.active_downloads[task_id]['widget']
                        item_widget.show_error("Downloaded file not found")
        
    def on_download_error(self, task_id, error):
        if task_id in self.active_downloads:
            item_widget = self.active_downloads[task_id]['widget']
            
            # Show user-friendly error message
            friendly_error = self.get_friendly_error_message(error)
            item_widget.show_error(friendly_error)
            
        self.update_controls()
        
    def get_friendly_error_message(self, error):
        """Convert technical errors to user-friendly messages"""
        error_str = str(error).lower()
        
        if "network" in error_str or "connection" in error_str:
            return "Network connection failed. Check your internet connection."
        elif "unavailable" in error_str or "not found" in error_str:
            return "Video not found or unavailable. Check the URL."
        elif "private" in error_str or "restricted" in error_str:
            return "Video is private or restricted. Cannot download."
        elif "sign in" in error_str or "login" in error_str:
            return "Video requires login. Cannot download private content."
        elif "quota" in error_str:
            return "Download quota exceeded. Try again later."
        elif "format" in error_str:
            return "Requested format not available. Try a different quality."
        elif "disk" in error_str or "space" in error_str:
            return "Disk space insufficient. Free up space and try again."
        else:
            return f"Download failed: {error}"
        
    def toggle_pause_all(self):
        active_downloads = self.download_manager.get_active_downloads()
        if active_downloads:
            all_paused = all(self.download_manager.is_paused(task_id) for task_id in active_downloads)
            
            for task_id in active_downloads:
                if all_paused:
                    self.download_manager.resume_download(task_id)
                    if task_id in self.active_downloads:
                        self.active_downloads[task_id]['widget'].update_status("Downloading...")
                else:
                    self.download_manager.pause_download(task_id)
                    if task_id in self.active_downloads:
                        self.active_downloads[task_id]['widget'].update_status("Paused")
            
            self.pause_btn.setText("Resume All" if all_paused else "Pause All")
        
    def cancel_all_downloads(self):
        if self.download_manager.get_download_count() > 0:
            reply = QMessageBox.question(
                self, "Cancel All", "Cancel all active downloads?",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                self.download_manager.cancel_all_downloads()
                # Only clear active downloads, keep completed ones
                for task_id in list(self.active_downloads.keys()):
                    row = self.downloads_list.row(self.active_downloads[task_id]['list_item'])
                    self.downloads_list.takeItem(row)
                self.active_downloads.clear()
                self.update_downloads_count()
                self.update_controls()
        
    def browse_download_location(self):
        directory = QFileDialog.getExistingDirectory(self, "Select Download Folder")
        if directory:
            self.location_input.setText(directory)
            
    def open_download_folder(self):
        download_dir = self.location_input.text() or self.settings_manager.download_directory
        if download_dir and os.path.exists(download_dir):
            file_url = QUrl.fromLocalFile(download_dir)
            QDesktopServices.openUrl(file_url)

    def update_downloads_count(self):
        active_count = len(self.active_downloads)
        completed_count = len(self.completed_downloads)
        self.downloads_count_label.setText(f"{active_count} active, {completed_count} completed")
        
    def update_controls(self):
        has_active_downloads = self.download_manager.get_download_count() > 0
        self.pause_btn.setEnabled(has_active_downloads)
        self.cancel_btn.setEnabled(has_active_downloads)
        
        active_downloads = self.download_manager.get_active_downloads()
        if active_downloads:
            all_paused = all(self.download_manager.is_paused(task_id) for task_id in active_downloads)
            self.pause_btn.setText("Resume All" if all_paused else "Pause All")
        
    def show_downloads_context_menu(self, position):
        item = self.downloads_list.itemAt(position)
        if not item:
            return
            
        item_widget = self.downloads_list.itemWidget(item)
        if not item_widget:
            return
            
        menu = QMenu(self)
        
        if item_widget.is_completed and item_widget.filepath:
            # For completed downloads
            open_action = QAction("Open File", self)
            open_folder_action = QAction("Open Folder", self)
            remove_action = QAction("Remove from List", self)
            
            open_action.triggered.connect(lambda: self.open_file(item_widget.filepath))
            open_folder_action.triggered.connect(lambda: self.open_folder(item_widget.filepath))
            remove_action.triggered.connect(lambda: self.remove_download_item(item))
            
            menu.addAction(open_action)
            menu.addAction(open_folder_action)
            menu.addSeparator()
            menu.addAction(remove_action)
        else:
            # For active/failed downloads
            cancel_action = QAction("Cancel Download", self)
            cancel_action.triggered.connect(lambda: self.cancel_single_download(item))
            menu.addAction(cancel_action)
        
        menu.exec_(self.downloads_list.viewport().mapToGlobal(position))
        
    def on_download_double_click(self, index):
        item = self.downloads_list.item(index.row())
        if not item:
            return
            
        item_widget = self.downloads_list.itemWidget(item)
        if item_widget and item_widget.is_completed and item_widget.filepath:
            self.open_file(item_widget.filepath)
            
    def cancel_single_download(self, item):
        item_widget = self.downloads_list.itemWidget(item)
        if item_widget and not item_widget.is_completed:
            # Find the task_id for this item
            for task_id, data in self.active_downloads.items():
                if data['list_item'] == item:
                    self.download_manager.cancel_download(task_id)
                    break
            
    def remove_download_item(self, item):
        row = self.downloads_list.row(item)
        self.downloads_list.takeItem(row)
        
    def open_file(self, filepath):
        if os.path.exists(filepath):
            file_url = QUrl.fromLocalFile(filepath)
            QDesktopServices.openUrl(file_url)
        else:
            QMessageBox.warning(self, "File Not Found", "The file no longer exists.")
            
    def open_folder(self, filepath):
        folder = str(Path(filepath).parent)
        if os.path.exists(folder):
            file_url = QUrl.fromLocalFile(folder)
            QDesktopServices.openUrl(file_url)
        else:
            QMessageBox.warning(self, "Folder Not Found", "The folder no longer exists.")
            
    def load_settings(self):
        self.location_input.setText(self.settings_manager.download_directory)
        
    def closeEvent(self, event):
        if self.download_manager.is_downloading():
            reply = QMessageBox.question(
                self, "Exit", "Downloads are in progress. Exit anyway?",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.No:
                event.ignore()
                return
                
        self.download_manager.stop_all()
        self.settings_manager.sync()
        self.cleanup_temp_files()
        event.accept()
    
    def cleanup_temp_files(self):
        """Clean up all temporary files in download directory"""
        download_dir = Path(self.location_input.text() or self.settings_manager.download_directory)
        
        if not download_dir.exists():
            return
            
        temp_patterns = ['*.part', '*.temp', '*.tmp', '*.ytdl', '*_temp.*', '*.part-*', '*.f*']
        
        cleaned_count = 0
        for pattern in temp_patterns:
            for temp_file in download_dir.glob(pattern):
                try:
                    temp_file.unlink()
                    cleaned_count += 1
                    pass
                except Exception as e:
                    pass

    