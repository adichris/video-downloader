import os
import time
from pathlib import Path
from dataclasses import dataclass
from typing import Optional, Dict, Any
from PySide6.QtCore import QThread, Signal, QObject, QMutex, QWaitCondition

try:
    import yt_dlp
except ImportError:
    print("Please install yt-dlp: pip install yt-dlp")
    raise

@dataclass
class DownloadTask:
    url: str
    download_dir: str
    quality: str = "Best Quality"
    format: str = "MP4"
    audio_only: bool = False
    download_subtitles: bool = False
    download_thumbnail: bool = False

class DownloadWorker(QThread):
    progress_signal = Signal(float, str, str)  # progress, speed, eta
    status_signal = Signal(str)
    info_signal = Signal(dict)
    finished_signal = Signal(str)
    error_signal = Signal(str)
    
    def __init__(self, task: DownloadTask):
        super().__init__()
        self.task = task
        self._is_paused = False
        self._is_cancelled = False
        self.mutex = QMutex()
        self.condition = QWaitCondition()
        
    def run(self):
        try:
            # Create download directory if it doesn't exist
            Path(self.task.download_dir).mkdir(parents=True, exist_ok=True)
            
            # Configure yt-dlp options
            ydl_opts = self.get_ydl_options()
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                # Get video info first
                self.status_signal.emit("Getting video information...")
                info = ydl.extract_info(self.task.url, download=False)
                self.info_signal.emit(info)
                
                if self._is_cancelled:
                    return
                    
                # Start download
                self.status_signal.emit("Starting download...")
                ydl.download([self.task.url])
                
                if not self._is_cancelled:
                    # Find the downloaded file
                    downloaded_file = self.find_downloaded_file(info)
                    self.finished_signal.emit(downloaded_file)
                    
        except Exception as e:
            if not self._is_cancelled:
                self.error_signal.emit(str(e))
                
    def get_ydl_options(self):
        opts = {
            'outtmpl': os.path.join(self.task.download_dir, '%(title)s.%(ext)s'),
            'progress_hooks': [self.progress_hook],
            'noplaylist': True,
        }
        
        # Quality settings
        if self.task.audio_only:
            opts['format'] = 'bestaudio/best'
            opts['postprocessors'] = [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }]
        else:
            if self.task.quality == "1080p":
                opts['format'] = 'bestvideo[height<=1080]+bestaudio/best[height<=1080]'
            elif self.task.quality == "720p":
                opts['format'] = 'bestvideo[height<=720]+bestaudio/best[height<=720]'
            elif self.task.quality == "480p":
                opts['format'] = 'bestvideo[height<=480]+bestaudio/best[height<=480]'
            elif self.task.quality == "360p":
                opts['format'] = 'bestvideo[height<=360]+bestaudio/best[height<=360]'
            else:  # Best Quality
                opts['format'] = 'bestvideo+bestaudio/best'
        
        # Subtitles
        if self.task.download_subtitles:
            opts['writesubtitles'] = True
            opts['writeautomaticsub'] = True
            opts['subtitleslangs'] = ['en']
            
        # Thumbnail
        if self.task.download_thumbnail:
            opts['writethumbnail'] = True
            opts['postprocessors'].append({'key': 'EmbedThumbnail'})
            
        return opts
        
    def progress_hook(self, d):
        if self._is_cancelled:
            raise Exception("Download cancelled")
            
        while self._is_paused:
            self.mutex.lock()
            self.condition.wait(self.mutex)
            self.mutex.unlock()
            
        if d['status'] == 'downloading':
            total_bytes = d.get('total_bytes') or d.get('total_bytes_estimate', 0)
            downloaded_bytes = d.get('downloaded_bytes', 0)
            
            if total_bytes > 0:
                progress = (downloaded_bytes / total_bytes) * 100
            else:
                progress = 0
                
            speed = d.get('_speed_str', 'N/A')
            eta = d.get('_eta_str', 'N/A')
            
            self.progress_signal.emit(progress, speed, eta)
            self.status_signal.emit(f"Downloading: {d.get('_percent_str', 'N/A')}")
            
        elif d['status'] == 'finished':
            self.status_signal.emit("Post-processing...")
            
    def find_downloaded_file(self, info):
        # This is a simplified implementation
        # In a real app, you'd want more robust file detection
        download_dir = Path(self.task.download_dir)
        files = list(download_dir.glob("*"))
        if files:
            return str(max(files, key=os.path.getctime))
        return ""
        
    def pause(self):
        self._is_paused = True
        
    def resume(self):
        self._is_paused = False
        self.condition.wakeAll()
        
    def cancel(self):
        self._is_cancelled = True
        self.resume()  # Wake up if paused

class DownloadManager(QObject):
    progress_signal = Signal(float, str, str)
    status_signal = Signal(str)
    info_signal = Signal(dict)
    finished_signal = Signal(str)
    error_signal = Signal(str)
    
    def __init__(self):
        super().__init__()
        self.current_worker: Optional[DownloadWorker] = None
        
    def start_download(self, task: DownloadTask):
        if self.current_worker and self.current_worker.isRunning():
            self.current_worker.cancel()
            self.current_worker.wait()
            
        self.current_worker = DownloadWorker(task)
        self.current_worker.progress_signal.connect(self.progress_signal)
        self.current_worker.status_signal.connect(self.status_signal)
        self.current_worker.info_signal.connect(self.info_signal)
        self.current_worker.finished_signal.connect(self.finished_signal)
        self.current_worker.error_signal.connect(self.error_signal)
        self.current_worker.start()
        
    def get_video_info(self, url: str):
        # This would run in a separate thread to get video info
        pass
        
    def pause_download(self):
        if self.current_worker:
            self.current_worker.pause()
            
    def resume_download(self):
        if self.current_worker:
            self.current_worker.resume()
            
    def cancel_download(self):
        if self.current_worker:
            self.current_worker.cancel()
            self.current_worker.wait()
            
    def is_downloading(self):
        return self.current_worker and self.current_worker.isRunning()
        
    def is_paused(self):
        return self.current_worker and self.current_worker._is_paused
        
    def stop_all(self):
        if self.current_worker:
            self.current_worker.cancel()
            self.current_worker.wait()