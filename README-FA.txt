نسخه اصلاح‌شده Weather Pro

محتویات:
- main.py: نسخه اصلاح‌شده؛ ارتباط HTTP با urllib استاندارد پایتون انجام می‌شود.
- buildozer.spec: تنظیمات ساخت اندروید در بخش [app] قرار گرفته‌اند.
- .github/workflows/build.yml: گردش‌کار ساخت APK در GitHub Actions.

روش استفاده:
1) محتویات این پوشه را در ریشه مخزن GitHub خود بارگذاری و فایل‌های قبلی را جایگزین کنید.
2) مسیر .github/workflows/build.yml باید دقیقاً حفظ شود.
3) در GitHub وارد Actions شوید و Build Weather Pro APK را اجرا کنید.
4) پس از موفقیت، از بخش Artifacts فایل Weather-Pro-APK را دانلود کنید.
5) فایل ZIP مربوط به Artifact را در گوشی باز کنید و APK را نصب کنید.

نکته:
ساخت APK در این محیط اجرا نشده است؛ باید Workflow در GitHub اجرا شود تا سازگاری نهایی SDK/NDK نیز تأیید شود.
