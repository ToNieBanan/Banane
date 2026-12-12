[app]
title = Banane
package.name = banane
package.domain = pl.toniebanan
source.dir = .
source.include_exts = py,png
source.include_patterns = main.py,icon.png,logo-banane.png
version = 1.0
version.code = 1
requirements = python3==3.11.5,kivy==2.3.0,pyjnius==1.6.1
orientation = portrait
fullscreen = 0
icon.filename = icon.png
presplash.filename = icon.png
android.permissions = INTERNET,ACCESS_NETWORK_STATE,REQUEST_INSTALL_PACKAGES
android.api = 33
android.minapi = 24
android.ndk = 25b
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True
# Przypiety stary, sprawdzony python-for-android (Python 3.11), jak w
# BANAN-Office i Banan-Launcher. Master p4a przeszedl na Pythona 3.14
# i psuje build (capture_logging, charset_normalizer cp314).
p4a.branch = v2024.01.21
p4a.bootstrap = sdl2

[buildozer]
log_level = 2
warn_on_root = 0
