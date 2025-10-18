#!/usr/bin/env python3
"""
Quick script to create ffmpeg directory structure
"""

import os
import shutil
from pathlib import Path

def setup_ffmpeg():
    """Setup ffmpeg directory for building"""
    ffmpeg_dir = Path("ffmpeg")
    
    # Create directory if it doesn't exist
    ffmpeg_dir.mkdir(exist_ok=True)
    
    # Check if ffmpeg.exe exists in root and copy it
    if Path("ffmpeg.exe").exists():
        shutil.copy2("ffmpeg.exe", ffmpeg_dir / "ffmpeg.exe")
        print("✅ Copied ffmpeg.exe to ffmpeg directory")
    
    # Create a placeholder if directory is empty
    if not any(ffmpeg_dir.iterdir()):
        (ffmpeg_dir / "README.txt").write_text(
            "FFmpeg directory\n"
            "Place FFmpeg binaries here for inclusion in the build.\n"
            "Download from: https://ffmpeg.org/download.html"
        )
        print("⚠️  FFmpeg directory is empty. Some features may not work.")
    
    print(f"✅ FFmpeg directory setup: {ffmpeg_dir.absolute()}")

if __name__ == "__main__":
    setup_ffmpeg()