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