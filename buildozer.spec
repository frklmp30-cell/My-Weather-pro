[app]
android.skip_update = True
title = Weather Pro
package.name = weatherpro
package.domain = org.weatherpro
source.dir = .
source.include_exts = py,kv,png,jpg,jpeg,ttf,otf,txt
version = 3.2
requirements = python3,kivy,requests,arabic-reshaper,python-bidi
orientation = portrait
fullscreen = 0

[buildozer]
log_level = 2
warn_on_root = 1

[app:android]
# Internet permission is required for Open-Meteo weather and geocoding APIs.
android.permissions = INTERNET
android.api = 35
android.build_tools_version = 35.0.0
android.minapi = 23
android.ndk = 27c
android.ndk_api = 23
android.archs = arm64-v8a
android.accept_sdk_license = True
android.sdk_path = /usr/local/lib/android/sdk
android.skip_update = False

[app:python]
# Keep default Python-for-Android settings.
