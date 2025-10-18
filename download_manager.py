import os
import time
import subprocess
from pathlib import Path
from dataclasses import dataclass
from typing import Optional, Dict, Any, List
from PySide6.QtCore import QThread, Signal, QObject, QMutex, QWaitCondition, QTimer

try:
    import yt_dlp
except ImportError:
    print("Please install yt-dlp: pip install yt-dlp")
    raise

@dataclass
class DownloadTask:
    url: str
    download_dir: str
    quality: str = "Best"
    format: str = "MP4"
    audio_only: bool = False
    download_subtitles: bool = False
    download_thumbnail: bool = False
    task_id: str = ""

class DownloadWorker(QThread):
    progress_signal = Signal(str, float, str, str)  # task_id, progress, speed, eta
    status_signal = Signal(str, str)  # task_id, status
    info_signal = Signal(str, dict)  # task_id, info
    finished_signal = Signal(str, str)  # task_id, filepath
    error_signal = Signal(str, str)  # task_id, error
    
    def __init__(self, task: DownloadTask):
        super().__init__()
        self.task = task
        self._is_paused = False
        self._is_cancelled = False
        self.mutex = QMutex()
        self.condition = QWaitCondition()
        self.last_progress = 0
        self.last_speed = ""
        self.last_eta = ""
    
    def run(self):
        try:
            # Create download directory if it doesn't exist
            Path(self.task.download_dir).mkdir(parents=True, exist_ok=True)
            
            # Configure yt-dlp options
            ydl_opts = self.get_ydl_options()
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                # Get video info first
                self.status_signal.emit(self.task.task_id, "Getting video information...")
                info = ydl.extract_info(self.task.url, download=False)
                self.info_signal.emit(self.task.task_id, info)
                
                if self._is_cancelled:
                    return
                    
                # Start download
                self.status_signal.emit(self.task.task_id, "Starting download...")
                ydl.download([self.task.url])
                
                if not self._is_cancelled:
                    # Find and merge downloaded files if needed
                    final_file = self.process_downloaded_files(info)
                    
                    # Clean up temporary files
                    self.cleanup_temp_files(info)
                    
                    self.finished_signal.emit(self.task.task_id, final_file)
                    
        except Exception as e:
            if not self._is_cancelled:
                # Clean up on error too
                try:
                    self.cleanup_temp_files(None)
                except:
                    pass
                self.error_signal.emit(self.task.task_id, str(e))
    
    def cleanup_temp_files(self, info):
        """Clean up partial and temporary files"""
        download_dir = Path(self.task.download_dir)
        
        # Clean up yt-dlp temporary files
        temp_patterns = [
            "*.part",
            "*.temp",
            "*.tmp",
            "*.ytdl",
            "*_temp.*",
            "*.part-*",
            "*.f*"  # Fragment files
        ]
        
        for pattern in temp_patterns:
            for temp_file in download_dir.glob(pattern):
                try:
                    temp_file.unlink()
                    print(f"Cleaned up temp file: {temp_file}")
                except Exception as e:
                    print(f"Could not delete temp file {temp_file}: {e}")
        
        # Clean up incomplete files that might be left behind
        if info and 'title' in info:
            title = info['title']
            # Remove any files that start with the title but aren't complete
            for file_path in download_dir.glob(f"{title}*"):
                try:
                    # Check if file is likely incomplete (small size or has temp extension)
                    if (file_path.suffix in ['.part', '.temp', '.tmp'] or 
                        file_path.stat().st_size < 1024):  # Less than 1KB
                        file_path.unlink()
                        print(f"Cleaned up incomplete file: {file_path}")
                except Exception as e:
                    print(f"Could not delete incomplete file {file_path}: {e}")
                                    
    def get_ydl_options(self):
        # Base options
        opts = {
            'outtmpl': os.path.join(self.task.download_dir, '%(title)s.%(ext)s'),
            'progress_hooks': [self.progress_hook],
            'noplaylist': True,
            'writethumbnail': self.task.download_thumbnail,
            'writeinfojson': False,
        }
        
        # For audio-only downloads
        if self.task.audio_only or self.task.quality == "Audio":
            opts['format'] = 'bestaudio/best'
            audio_format_map = {
                "MP3": "mp3",
                "M4A": "m4a", 
                "WAV": "wav",
                "AAC": "aac",
                "OGG": "ogg"
            }
            audio_format = audio_format_map.get(self.task.format, "mp3")
            
            opts['postprocessors'] = [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': audio_format,
                'preferredquality': '192',
            }]
        else:
            # For video downloads, use formats that include both audio and video
            # or will be automatically merged
            if self.task.quality == "1080p":
                # Prefer formats that include both audio and video
                opts['format'] = 'best[height<=1080]/bestvideo[height<=1080]+bestaudio/best[height<=1080]'
            elif self.task.quality == "720p":
                opts['format'] = 'best[height<=720]/bestvideo[height<=720]+bestaudio/best[height<=720]'
            elif self.task.quality == "480p":
                opts['format'] = 'best[height<=480]/bestvideo[height<=480]+bestaudio/best[height<=480]'
            elif self.task.quality == "360p":
                opts['format'] = 'best[height<=360]/bestvideo[height<=360]+bestaudio/best[height<=360]'
            else:  # Best Quality
                # Prefer single file formats first, then fallback to separate streams
                opts['format'] = 'best/bestvideo+bestaudio'
            
            # Force merging of video and audio streams
            opts['postprocessors'] = [{
                'key': 'FFmpegVideoConvertor',
                'preferedformat': self.task.format.lower(),
            }]
            
            # Additional options to ensure proper merging
            opts['merge_output_format'] = self.task.format.lower()
        
        # Subtitles
        if self.task.download_subtitles:
            opts['writesubtitles'] = True
            opts['writeautomaticsub'] = True
            opts['subtitleslangs'] = ['en']
            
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
            
            if (abs(progress - self.last_progress) > 0.5 or 
                speed != self.last_speed or 
                eta != self.last_eta):
                
                self.progress_signal.emit(self.task.task_id, progress, speed, eta)
                self.last_progress = progress
                self.last_speed = speed
                self.last_eta = eta
            
            self.status_signal.emit(self.task.task_id, f"Downloading: {d.get('_percent_str', 'N/A')}")
            
        elif d['status'] == 'finished':
            self.status_signal.emit(self.task.task_id, "Processing...")
                
    def process_downloaded_files(self, info):
        """Process downloaded files and merge if necessary"""
        download_dir = Path(self.task.download_dir)
        
        if not download_dir.exists():
            return os.path.join(self.task.download_dir, f"{info.get('title', 'video')}.{self.task.format.lower()}")
        
        # Get all files in download directory, sorted by modification time (newest first)
        files = sorted(download_dir.glob("*"), key=lambda x: x.stat().st_mtime, reverse=True)
        
        # Filter files that match our expected patterns
        video_files = []
        audio_files = []
        
        for file in files:
            if file.suffix.lower() in ['.mp4', '.webm', '.mkv', '.avi', '.mov', '.flv']:
                video_files.append(file)
            elif file.suffix.lower() in ['.m4a', '.mp3', '.wav', '.aac', '.ogg']:
                audio_files.append(file)
        
        # For audio-only downloads
        if self.task.audio_only:
            if audio_files:
                # Return the most recent audio file
                return str(audio_files[0])
            # Fallback to video files if no audio files found
            if video_files:
                return str(video_files[0])
        
        # For video downloads
        if video_files:
            # Try to find files that match the expected title pattern
            title = info.get('title', '').replace('/', '_').replace('\\', '_')  # Sanitize title
            matching_files = []
            
            for file in video_files:
                # Check if filename contains parts of the title (case insensitive)
                if title and title.lower() in file.name.lower():
                    matching_files.append(file)
            
            # Prefer files that match the title
            if matching_files:
                # Return the most recent matching file
                return str(matching_files[0])
            
            # If no title matches, return the most recent video file
            return str(video_files[0])
        
        # Fallback: construct filename from info
        title = info.get('title', 'video').replace('/', '_').replace('\\', '_')
        ext = self.task.format.lower() if not self.task.audio_only else 'mp3'
        expected_file = download_dir / f"{title}.{ext}"
        
        if expected_file.exists():
            return str(expected_file)
        
        # Last resort: return any recent file
        if files:
            return str(files[0])
        
        return os.path.join(self.task.download_dir, f"{title}.{ext}")

    def pause(self):
        self._is_paused = True
        
    def resume(self):
        self._is_paused = False
        self.condition.wakeAll()
        
    def cancel(self):
        self._is_cancelled = True
        try:
            self.cleanup_temp_files(None)
        except:
            pass
        self.resume()

class InfoWorker(QThread):
    info_signal = Signal(str, dict)
    error_signal = Signal(str, str)
    
    def __init__(self, url: str):
        super().__init__()
        self.url = url
        
    def run(self):
        try:
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(self.url, download=False)
                self.info_signal.emit(self.url, info)
                
        except Exception as e:
            self.error_signal.emit(self.url, str(e))

class DownloadManager(QObject):
    progress_signal = Signal(str, float, str, str)
    status_signal = Signal(str, str)
    info_signal = Signal(str, dict)
    finished_signal = Signal(str, str)
    error_signal = Signal(str, str)
    
    def __init__(self):
        super().__init__()
        self.active_downloads: Dict[str, DownloadWorker] = {}
        self.info_workers: Dict[str, InfoWorker] = {}
        self.max_concurrent = 3
        
    def start_download(self, task: DownloadTask):
        if len(self.active_downloads) >= self.max_concurrent:
            raise Exception(f"Maximum concurrent downloads ({self.max_concurrent}) reached")
            
        if not task.task_id:
            task.task_id = f"task_{len(self.active_downloads)}_{int(time.time())}"
            
        worker = DownloadWorker(task)
        worker.progress_signal.connect(self.progress_signal)
        worker.status_signal.connect(self.status_signal)
        worker.finished_signal.connect(self.on_download_finished)
        worker.error_signal.connect(self.on_download_error)
        
        self.active_downloads[task.task_id] = worker
        worker.start()
        
        return task.task_id
        
    def get_video_info(self, url: str):
        if url in self.info_workers:
            self.info_workers[url].terminate()
            self.info_workers[url].wait()
            
        worker = InfoWorker(url)
        worker.info_signal.connect(self.info_signal)
        worker.error_signal.connect(lambda url, e: None)
        self.info_workers[url] = worker
        worker.start()
        
    def pause_download(self, task_id: str):
        if task_id in self.active_downloads:
            self.active_downloads[task_id].pause()
            
    def resume_download(self, task_id: str):
        if task_id in self.active_downloads:
            self.active_downloads[task_id].resume()
            
    def cancel_download(self, task_id: str):
        if task_id in self.active_downloads:
            self.active_downloads[task_id].cancel()
            self.active_downloads[task_id].wait()
            del self.active_downloads[task_id]
            
    def cancel_all_downloads(self):
        for task_id in list(self.active_downloads.keys()):
            self.cancel_download(task_id)
            
    def is_downloading(self, task_id: str = None):
        if task_id:
            return task_id in self.active_downloads and self.active_downloads[task_id].isRunning()
        return len(self.active_downloads) > 0
        
    def is_paused(self, task_id: str):
        return (task_id in self.active_downloads and 
                self.active_downloads[task_id]._is_paused)
        
    def get_active_downloads(self):
        return list(self.active_downloads.keys())
        
    def get_download_count(self):
        return len(self.active_downloads)
        
    def can_start_download(self):
        return self.get_download_count() < self.max_concurrent
        
    def on_download_finished(self, task_id: str, filepath: str):
        if task_id in self.active_downloads:
            del self.active_downloads[task_id]
        self.finished_signal.emit(task_id, filepath)
        
    def on_download_error(self, task_id: str, error: str):
        if task_id in self.active_downloads:
            del self.active_downloads[task_id]
        self.error_signal.emit(task_id, error)
        
    def stop_all(self):
        for worker in self.info_workers.values():
            if worker.isRunning():
                worker.terminate()
                worker.wait()
        self.info_workers.clear()
        
        self.cancel_all_downloads()