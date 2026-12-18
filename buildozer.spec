[app]
title = Weather Pro
package.name = weatherpro
package.domain = org.weatherpro
source.dir = .
source.include_exts = py,kv,png,jpg,jpeg,ttf,otf,txt
version = 3.2

# requests removed: urllib is part of Python's standard library.
requirements = python3,kivy,arabic-reshaper,python-bidi

orientation = portrait
fullscreen = 0

# Internet permission for Open-Meteo weather and geocoding APIs.
android.permissions = INTERNET
android.api = 35
android.minapi = 24
android.ndk = 27c
android.ndk_api = 24
android.archs = arm64-v8a
android.accept_sdk_license = True
p4a.branch = develop
[buildozer]
log_level = 2
warn_on_root = 1
