import os
import sys
import subprocess
import platform
import urllib.request
import zipfile
import tarfile
import tempfile
import shutil
from pathlib import Path

class DependencyInstaller:
    def __init__(self):
        self.system = platform.system().lower()
        self.architecture = platform.machine().lower()
        self.temp_dir = tempfile.mkdtemp()
        self.ffmpeg_path = None
        
    def check_python_version(self):
        """Check if Python version is compatible"""
        if sys.version_info < (3, 7):
            print("❌ Python 3.7 or higher is required")
            return False
        print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} is compatible")
        return True
    
    def install_pip_dependencies(self):
        """Install required Python packages"""
        dependencies = [
            "PySide6",
            "yt-dlp",
            "requests"
        ]
        
        print("\n📦 Installing Python dependencies...")
        
        for package in dependencies:
            try:
                # Check if package is already installed
                subprocess.run([sys.executable, "-m", "pip", "show", package], 
                             capture_output=True, check=True)
                print(f"✅ {package} is already installed")
            except subprocess.CalledProcessError:
                # Package not installed, install it
                print(f"📥 Installing {package}...")
                try:
                    subprocess.run([sys.executable, "-m", "pip", "install", package], 
                                 check=True, capture_output=True)
                    print(f"✅ {package} installed successfully")
                except subprocess.CalledProcessError as e:
                    print(f"❌ Failed to install {package}: {e}")
                    return False
        return True
    
    def get_ffmpeg_download_url(self):
        """Get the appropriate FFmpeg download URL for the current platform"""
        if self.system == "windows":
            if "64" in self.architecture:
                return "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip"
            else:
                return "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win32-gpl.zip"
        
        elif self.system == "darwin":  # macOS
            return "https://evermeet.cx/ffmpeg/ffmpeg-6.0.zip"
        
        elif self.system == "linux":
            if "64" in self.architecture:
                return "https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz"
            else:
                return "https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-i686-static.tar.xz"
        
        return None
    
    def download_file(self, url, filename):
        """Download a file from URL"""
        try:
            print(f"📥 Downloading {filename}...")
            urllib.request.urlretrieve(url, filename)
            return True
        except Exception as e:
            print(f"❌ Download failed: {e}")
            return False
    
    def extract_ffmpeg_windows(self, zip_path):
        """Extract FFmpeg on Windows"""
        try:
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                # Find the bin directory
                for file in zip_ref.namelist():
                    if file.endswith('bin/ffmpeg.exe'):
                        # Extract to temp directory
                        zip_ref.extract(file, self.temp_dir)
                        extracted_path = os.path.join(self.temp_dir, file)
                        
                        # Create app directory if it doesn't exist
                        app_dir = os.path.dirname(os.path.abspath(__file__))
                        ffmpeg_dir = os.path.join(app_dir, "ffmpeg")
                        os.makedirs(ffmpeg_dir, exist_ok=True)
                        
                        # Copy ffmpeg.exe to app directory
                        ffmpeg_exe = os.path.join(ffmpeg_dir, "ffmpeg.exe")
                        shutil.copy2(extracted_path, ffmpeg_exe)
                        self.ffmpeg_path = ffmpeg_exe
                        return True
            return False
        except Exception as e:
            print(f"❌ Extraction failed: {e}")
            return False
    
    def extract_ffmpeg_linux(self, tar_path):
        """Extract FFmpeg on Linux"""
        try:
            with tarfile.open(tar_path, 'r:xz') as tar_ref:
                # Extract to temp directory
                tar_ref.extractall(self.temp_dir)
                
                # Find ffmpeg binary
                for root, dirs, files in os.walk(self.temp_dir):
                    if 'ffmpeg' in files and not 'ffmpeg' in root:
                        ffmpeg_path = os.path.join(root, 'ffmpeg')
                        if os.path.isfile(ffmpeg_path) and os.access(ffmpeg_path, os.X_OK):
                            
                            # Create app directory
                            app_dir = os.path.dirname(os.path.abspath(__file__))
                            ffmpeg_dir = os.path.join(app_dir, "ffmpeg")
                            os.makedirs(ffmpeg_dir, exist_ok=True)
                            
                            # Copy to app directory
                            dest_path = os.path.join(ffmpeg_dir, "ffmpeg")
                            shutil.copy2(ffmpeg_path, dest_path)
                            os.chmod(dest_path, 0o755)  # Make executable
                            self.ffmpeg_path = dest_path
                            return True
            return False
        except Exception as e:
            print(f"❌ Extraction failed: {e}")
            return False
    
    def extract_ffmpeg_macos(self, zip_path):
        """Extract FFmpeg on macOS"""
        try:
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                # Extract ffmpeg binary
                zip_ref.extract('ffmpeg', self.temp_dir)
                extracted_path = os.path.join(self.temp_dir, 'ffmpeg')
                
                # Create app directory
                app_dir = os.path.dirname(os.path.abspath(__file__))
                ffmpeg_dir = os.path.join(app_dir, "ffmpeg")
                os.makedirs(ffmpeg_dir, exist_ok=True)
                
                # Copy to app directory
                dest_path = os.path.join(ffmpeg_dir, "ffmpeg")
                shutil.copy2(extracted_path, dest_path)
                os.chmod(dest_path, 0o755)  # Make executable
                self.ffmpeg_path = dest_path
                return True
        except Exception as e:
            print(f"❌ Extraction failed: {e}")
            return False
    
    def install_ffmpeg(self):
        """Install FFmpeg for the current platform"""
        print("\n🎬 Installing FFmpeg...")
        
        # First, check if ffmpeg is already in PATH
        try:
            subprocess.run(["ffmpeg", "-version"], capture_output=True, check=True)
            print("✅ FFmpeg is already installed in system PATH")
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            pass
        
        # Check if we already have ffmpeg in app directory
        app_dir = os.path.dirname(os.path.abspath(__file__))
        local_ffmpeg = None
        
        if self.system == "windows":
            local_ffmpeg = os.path.join(app_dir, "ffmpeg", "ffmpeg.exe")
        else:
            local_ffmpeg = os.path.join(app_dir, "ffmpeg", "ffmpeg")
        
        if local_ffmpeg and os.path.exists(local_ffmpeg):
            print("✅ FFmpeg is already installed locally")
            self.ffmpeg_path = local_ffmpeg
            return True
        
        # Download and install FFmpeg
        download_url = self.get_ffmpeg_download_url()
        if not download_url:
            print("❌ Unsupported platform for automatic FFmpeg installation")
            return False
        
        filename = os.path.join(self.temp_dir, f"ffmpeg_download.{'zip' if self.system == 'windows' or self.system == 'darwin' else 'tar.xz'}")
        
        if not self.download_file(download_url, filename):
            return False
        
        # Extract based on platform
        success = False
        if self.system == "windows":
            success = self.extract_ffmpeg_windows(filename)
        elif self.system == "linux":
            success = self.extract_ffmpeg_linux(filename)
        elif self.system == "darwin":
            success = self.extract_ffmpeg_macos(filename)
        
        if success and self.ffmpeg_path:
            print(f"✅ FFmpeg installed successfully at: {self.ffmpeg_path}")
            return True
        else:
            print("❌ FFmpeg installation failed")
            return False
    
    def setup_environment(self):
        """Set up environment variables"""
        if self.ffmpeg_path:
            ffmpeg_dir = os.path.dirname(self.ffmpeg_path)
            # Add to PATH for current process
            os.environ["PATH"] = ffmpeg_dir + os.pathsep + os.environ["PATH"]
            print(f"✅ Added FFmpeg to PATH: {ffmpeg_dir}")
    
    def verify_installation(self):
        """Verify that all components are working"""
        print("\n🔍 Verifying installation...")
        
        # Verify Python packages
        try:
            import PySide6
            import yt_dlp
            import requests
            print("✅ All Python packages imported successfully")
        except ImportError as e:
            print(f"❌ Python package import failed: {e}")
            return False
        
        # Verify FFmpeg
        try:
            if self.ffmpeg_path:
                result = subprocess.run([self.ffmpeg_path, "-version"], 
                                      capture_output=True, text=True, check=True)
                if "ffmpeg version" in result.stdout:
                    print("✅ FFmpeg is working correctly")
                else:
                    print("❌ FFmpeg verification failed")
                    return False
            else:
                # Try system ffmpeg
                result = subprocess.run(["ffmpeg", "-version"], 
                                      capture_output=True, text=True)
                if result.returncode == 0 and "ffmpeg version" in result.stdout:
                    print("✅ System FFmpeg is working correctly")
                else:
                    print("❌ No working FFmpeg found")
                    return False
        except Exception as e:
            print(f"❌ FFmpeg verification failed: {e}")
            return False
        
        return True
    
    def cleanup(self):
        """Clean up temporary files"""
        try:
            shutil.rmtree(self.temp_dir)
            print("✅ Temporary files cleaned up")
        except:
            pass
    
    def install_all(self):
        """Install all dependencies"""
        print("🚀 Starting Video Downloader Installation...")
        print(f"📋 Platform: {platform.system()} {platform.machine()}")
        
        try:
            if not self.check_python_version():
                return False
            
            if not self.install_pip_dependencies():
                return False
            
            if not self.install_ffmpeg():
                print("⚠️  FFmpeg installation failed. Some features may not work.")
            
            self.setup_environment()
            
            if not self.verify_installation():
                return False
            
            print("\n🎉 Installation completed successfully!")
            print("\n📝 Next steps:")
            print("   1. Run 'python main.py' to start the application")
            print("   2. If you encounter issues, restart your terminal/command prompt")
            
            return True
            
        except Exception as e:
            print(f"❌ Installation failed: {e}")
            return False
        finally:
            self.cleanup()

def main():
    installer = DependencyInstaller()
    success = installer.install_all()
    
    if success:
        print("\n✅ Video Downloader is ready to use!")
        # Ask if user wants to start the application
        response = input("\n🎯 Start Video Downloader now? (y/n): ").lower().strip()
        if response in ['y', 'yes']:
            try:
                print("🚀 Starting Video Downloader...")
                subprocess.run([sys.executable, "main.py"])
            except Exception as e:
                print(f"❌ Failed to start application: {e}")
    else:
        print("\n❌ Installation failed. Please check the errors above.")
        sys.exit(1)

if __name__ == "__main__":
    main()