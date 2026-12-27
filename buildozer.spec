[app]

# (str) Title of your application
title = Zibro Massager

# (str) Package name
package.name = zibromassager

# (str) Package domain (needed for android/ios packaging)
package.domain = org.zibro

# (str) Source code where the main.py live
source.dir = .

# (list) Source files to include (let empty to include all the files)
source.include_exts = py,png,jpg,kv,atlas,json,sqlite,db

# (list) List of inclusions using pattern matching
source.include_patterns = config.json,*.py

# (str) Application versioning (method 1)
version = 1.0.0

# (list) Application requirements
# comma separated e.g. requirements = sqlite3,kivy
requirements = python3,kivy,fastapi,uvicorn,requests,urllib3,certifi,charset-normalizer,idna,sqlite3

# (str) Custom source folders for requirements
# requirements.source.kivy = ../../kivy

# (str) Presplash of the application
#presplash.filename = %(source.dir)s/data/presplash.png

# (str) Icon of the application
#icon.filename = %(source.dir)s/data/icon.png

# (str) Supported orientation (one of landscape, sensorLandscape, portrait or all)
orientation = portrait

# (list) List of service to declare
#services = NAME:ENTRYPOINT_TO_PY

#
# OSX Specific
#

#
# Android specific
#

# (bool) Indicate if the application should be fullscreen or not
fullscreen = 0

# (string) Presplash background color (for android)
#android.presplash_color = #FFFFFF

# (string) Window background color (for android)
#android.presplash_bgcolor = #FFFFFF

# (list) Permissions
android.permissions = INTERNET,ACCESS_NETWORK_STATE,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE

# (int) Target Android API, should be as high as possible.
android.api = 33

# (int) Minimum API your APK will support.
android.minapi = 21

# (int) Android SDK version to use
android.sdk = 33

# (str) Android NDK version to use
android.ndk = 25b

# (str) Android build-tools version to use (prevents rc/missing aidl issues)
android.build_tools_version = 33.0.2

# (bool) Use --private data storage (True) or --dir public storage (False)
android.private_storage = True

# (str) Android entry point, default is ok for Kivy-based app
#android.entrypoint = org.kivy.android.PythonActivity

# (list) pattern to add as assets
#android.add_assets =

# (list) add custom jars to Android (path to jar files)
#android.add_jars = foo.jar,bar.jar

# (list) add objecs to Android (path to .so files)
#android.add_libs_armeabi_v7a = libs/android/armeabi-v7a/*.so
#android.add_libs_arm64_v8a = libs/android/arm64-v8a/*.so

# (bool) Indicate whether the game should be resigned
#android. resign_apk = False

# (str) Python for android branch to use, defaults to master
p4a.branch = master

# (bool) Accept SDK license automatically (used by buildozer)
android.accept_sdk_license = True

# (list) The Android archs to build for, choices: armeabi-v7a, arm64-v8a, x86, x86_64
android.archs = arm64-v8a, armeabi-v7a

# (bool) enables Android auto backup feature (Android API >=23)
android.allow_backup = True

# (str) XML file for custom backup rules (see android.allow_backup)
#android.backup_rules =

# (str) If you need to force a particular Android ABI or API level,
# please check the docs for more information.
#android.gradle_dependencies =

# (str) location for Android SDK (if set, overrides buildozer default)
#android.sdk_path =

# (str) location for Android NDK (if set, overrides buildozer default)
#android.ndk_path =

# (bool) copy libs to lib/armeabi or lib/arm64
#android.copy_libs = 1

# (str) The format used to package the app for release mode (aab or apk or aar)
android.release_artifact = apk

# (str) The format used to package the app for debug mode (aab or apk or aar)
android.debug_artifact = apk

[buildozer]

# (int) Log level (0 = error only, 1 = info, 2 = debug (with command output))
log_level = 2

# (int) Display warning if run as root (not recommended)
warn_on_root = 1

# (str) Path to build artifact storage, relative to spec file
#build_dir = ./.buildozer

# (str) Path to build output (i.e. tmpdir) storage
#bin_dir = ./bin
 
