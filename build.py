import os
import sys
import subprocess
import shutil
import uuid
from pathlib import Path

def check_ffmpeg():
    """Check if FFmpeg directory exists and create it if needed"""
    ffmpeg_dir = Path("ffmpeg")
    if not ffmpeg_dir.exists():
        print("⚠️  FFmpeg directory not found. Creating empty directory...")
        ffmpeg_dir.mkdir(exist_ok=True)
        
        # Check if we have ffmpeg.exe in root directory
        if Path("ffmpeg.exe").exists():
            shutil.copy2("ffmpeg.exe", ffmpeg_dir / "ffmpeg.exe")
            print("✅ Copied ffmpeg.exe to ffmpeg directory")
        else:
            print("⚠️  No FFmpeg binary found. Some features may not work.")
    
    return ffmpeg_dir.exists()

def build_executable():
    """Build the application into an executable"""
    print("🔨 Building Video Downloader executable...")
    
    # Check if PyInstaller is installed
    try:
        import PyInstaller
    except ImportError:
        print("📥 Installing PyInstaller...")
        subprocess.run([sys.executable, "-m", "pip", "install", "pyinstaller"], check=True)
    
    # Check and setup FFmpeg directory
    check_ffmpeg()
    
    # Create build directory
    build_dir = Path("build")
    dist_dir = Path("dist")
    
    if build_dir.exists():
        shutil.rmtree(build_dir)
    if dist_dir.exists():
        shutil.rmtree(dist_dir)
    
    # Determine platform-specific options
    is_windows = os.name == 'nt'
    
    # PyInstaller command
    cmd = [
        "pyinstaller",
        "--name=VideoDownloader",
        "--onefile",
        "--windowed",
        "--noconfirm",
        "--clean"
    ]
    
    # Add icon if exists
    if Path("icon.ico").exists():
        cmd.append("--icon=icon.ico")
    
    # Add data files
    if Path("ffmpeg").exists():
        if is_windows:
            cmd.append("--add-data=ffmpeg;ffmpeg")
        else:
            cmd.append("--add-data=ffmpeg:ffmpeg")
    
    # Add hidden imports for PySide6 and yt-dlp
    cmd.extend([
        "--hidden-import=PySide6.QtCore",
        "--hidden-import=PySide6.QtGui", 
        "--hidden-import=PySide6.QtWidgets",
        "--hidden-import=PySide6.QtNetwork",
        "--hidden-import=yt_dlp",
        "--hidden-import=yt_dlp.extractor",
        "--hidden-import=requests",
        "main.py"
    ])
    
    try:
        print("🚀 Running PyInstaller...")
        print(f"Command: {' '.join(cmd)}")
        subprocess.run(cmd, check=True)
        
        # Verify the executable was created
        if is_windows:
            exe_path = dist_dir / "VideoDownloader.exe"
        else:
            exe_path = dist_dir / "VideoDownloader"
        
        if exe_path.exists():
            print(f"✅ Executable built successfully: {exe_path}")
            
            # Create portable package
            create_portable_package(exe_path)
            return True
        else:
            print("❌ Executable was not created")
            return False
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Build failed: {e}")
        return False
    except Exception as e:
        print(f"❌ Build error: {e}")
        return False

def create_portable_package(exe_path):
    """Create a portable package"""
    print("📦 Creating portable package...")
    portable_dir = Path("VideoDownloader_Portable")
    
    if portable_dir.exists():
        shutil.rmtree(portable_dir)
    
    portable_dir.mkdir()
    
    # Copy executable
    shutil.copy2(exe_path, portable_dir / exe_path.name)
    
    # Copy ffmpeg directory if it exists
    ffmpeg_src = Path("ffmpeg")
    if ffmpeg_src.exists() and any(ffmpeg_src.iterdir()):
        shutil.copytree(ffmpeg_src, portable_dir / "ffmpeg")
        print("✅ FFmpeg included in portable package")
    
    # Create a readme file
    create_readme(portable_dir)
    
    print(f"✅ Portable package created: {portable_dir}")

def create_readme(portable_dir):
    """Create README file for portable package"""
    readme_content = """Video Downloader - Portable Edition
===================================

Just run the executable to start the application.
No installation required!

Features:
- Download videos from YouTube, Vimeo, and 1000+ sites
- Multiple quality options (1080p, 720p, 480p, Audio only)
- Audio extraction
- Built-in FFmpeg for video processing

System Requirements:
- Windows 7 or later
- No additional software needed

Troubleshooting:
- If the app doesn't start, try running as Administrator
- Ensure your antivirus doesn't block the application
- For YouTube downloads, ensure you have a stable internet connection

Support:
Contact: 0599784780
"""
    
    with open(portable_dir / "README.txt", "w", encoding="utf-8") as f:
        f.write(readme_content)

def create_innosetup_script():
    """Create Inno Setup script for Windows installer"""
    if os.name != 'nt':
        print("⚠️  Inno Setup installer creation is only supported on Windows")
        return None
    
    # Generate a proper GUID for the AppId
    app_id = str(uuid.uuid4()).upper()
    
    iss_content = f"""; Video Downloader - Inno Setup Script
; Generated automatically

#define MyAppName "Video Downloader"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Addai"
#define MyAppURL "https://github.com/your-repo/video-downloader"
#define MyAppExeName "VideoDownloader.exe"

[Setup]
AppId={{{app_id}}}
AppName={{#MyAppName}}
AppVersion={{#MyAppVersion}}
AppPublisher={{#MyAppPublisher}}
AppPublisherURL={{#MyAppURL}}
AppSupportURL={{#MyAppURL}}
AppUpdatesURL={{#MyAppURL}}
DefaultDirName={{autopf}}\\{{#MyAppName}}
DefaultGroupName={{#MyAppName}}
AllowNoIcons=yes
; Uncomment the following line to run in non administrative install mode (install for current user only.)
;PrivilegesRequired=lowest
OutputDir=Output
OutputBaseFilename=VideoDownloader_Setup
Compression=lzma
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{{cm:CreateDesktopIcon}}"; GroupDescription: "{{cm:AdditionalIcons}}"; Flags: unchecked

[Files]
Source: "dist\\VideoDownloader.exe"; DestDir: "{{app}}"; Flags: ignoreversion
Source: "ffmpeg\\*"; DestDir: "{{app}}\\ffmpeg"; Flags: ignoreversion recursesubdirs createallsubdirs
; NOTE: Don't use "Flags: ignoreversion" on any shared system files

[Icons]
Name: "{{group}}\\{{#MyAppName}}"; Filename: "{{app}}\\{{#MyAppExeName}}"
Name: "{{autodesktop}}\\{{#MyAppName}}"; Filename: "{{app}}\\{{#MyAppExeName}}"; Tasks: desktopicon

[Run]
Filename: "{{app}}\\{{#MyAppExeName}}"; Description: "{{cm:LaunchProgram,{{#StringChange(MyAppName, '&', '&&')}}}}"; Flags: nowait postinstall skipifsilent
"""
    
    iss_path = Path("VideoDownloader.iss")
    with open(iss_path, "w", encoding="utf-8") as f:
        f.write(iss_content)
    
    print(f"✅ Created Inno Setup script with AppId: {app_id}")
    return iss_path

def create_installer():
    """Create an installer package using Inno Setup"""
    if os.name != 'nt':
        print("⚠️  Installer creation is only supported on Windows")
        return False
    
    # Check if Inno Setup is installed
    inno_paths = [
        r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
        r"C:\Program Files\Inno Setup 6\ISCC.exe",
        r"C:\Program Files (x86)\Inno Setup 5\ISCC.exe",
        r"C:\Program Files\Inno Setup 5\ISCC.exe"
    ]
    
    iscc_path = None
    for path in inno_paths:
        if Path(path).exists():
            iscc_path = path
            break
    
    if not iscc_path:
        print("❌ Inno Setup not found. Please install Inno Setup 5 or 6.")
        print("📥 Download from: https://jrsoftware.org/isdl.php")
        return False
    
    # Create Inno Setup script
    iss_path = create_innosetup_script()
    if not iss_path:
        return False
    
    # Create output directory
    output_dir = Path("Output")
    output_dir.mkdir(exist_ok=True)
    
    try:
        print("🔨 Building installer with Inno Setup...")
        cmd = [iscc_path, str(iss_path)]
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print(result.stdout)
        
        if result.stderr:
            print("Inno Setup warnings/errors:")
            print(result.stderr)
        
        # Check if installer was created
        if output_dir.exists() and any(output_dir.glob("*.exe")):
            installer_exe = list(output_dir.glob("*.exe"))[0]
            print(f"✅ Installer created successfully: {installer_exe}")
            return True
        else:
            print("❌ Installer was not created")
            return False
            
    except subprocess.CalledProcessError as e:
        print(f"❌ Installer build failed: {e}")
        if e.stdout:
            print("Inno Setup output:")
            print(e.stdout)
        if e.stderr:
            print("Inno Setup errors:")
            print(e.stderr)
        return False
    except Exception as e:
        print(f"❌ Installer error: {e}")
        return False

def main():
    print("🎬 Video Downloader - Build System")
    print("=" * 40)
    print("1. Build executable only")
    print("2. Build executable and create installer (Windows)")
    print("3. Create portable package from existing build")
    
    choice = input("\nSelect option (1-3): ").strip()
    
    success = False
    if choice == "1":
        success = build_executable()
    elif choice == "2":
        # First build executable
        if build_executable():
            # Then create installer
            success = create_installer()
        else:
            success = False
    elif choice == "3":
        # Create portable package from existing build
        dist_dir = Path("dist")
        if dist_dir.exists():
            if os.name == 'nt':
                exe_path = dist_dir / "VideoDownloader.exe"
            else:
                exe_path = dist_dir / "VideoDownloader"
            
            if exe_path.exists():
                create_portable_package(exe_path)
                success = True
            else:
                print("❌ No built executable found. Please build first.")
                success = False
        else:
            print("❌ No build directory found. Please build first.")
            success = False
    else:
        print("❌ Invalid choice")
        success = False
    
    if success:
        print("\n🎉 Build process completed successfully!")
        print("\n📁 Created files:")
        if Path("dist/VideoDownloader.exe").exists():
            print("   - dist/VideoDownloader.exe (Standalone executable)")
        if Path("VideoDownloader_Portable").exists():
            print("   - VideoDownloader_Portable/ (Portable package)")
        if Path("Output").exists() and any(Path("Output").glob("*.exe")):
            installer = list(Path("Output").glob("*.exe"))[0]
            print(f"   - {installer} (Windows installer)")
    else:
        print("\n❌ Build process failed!")
        sys.exit(1)

if __name__ == "__main__":
    main()