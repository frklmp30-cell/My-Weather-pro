# ==========================================
# WEATHER PRO 3.2 - DAILY TEMPERATURE GLYPH FIX
# Keeps the existing app logic; records startup errors to a file.
# ==========================================

import os
import sys
import traceback
import faulthandler

APP_DIR = os.path.dirname(os.path.abspath(__file__))
CRASH_LOG = os.path.join(APP_DIR, "weather_crash.log")

def _write_crash_report(exc_type, exc_value, exc_tb):
    try:
        with open(CRASH_LOG, "a", encoding="utf-8") as _log:
            _log.write("\\n\\n===== UNHANDLED PYTHON ERROR =====\\n")
            traceback.print_exception(exc_type, exc_value, exc_tb, file=_log)
            _log.flush()
    except Exception:
        pass
    sys.__excepthook__(exc_type, exc_value, exc_tb)

sys.excepthook = _write_crash_report

try:
    _faulthandler_file = open(CRASH_LOG, "a", encoding="utf-8")
    faulthandler.enable(file=_faulthandler_file, all_threads=True)
except Exception:
    _faulthandler_file = None

try:
    with open(CRASH_LOG, "a", encoding="utf-8") as _log:
        _log.write("\\n===== WEATHER PRO 3.2 STARTUP =====\\n")
        _log.write("Python: " + sys.version.replace("\\n", " ") + "\\n")
        _log.write("Script: " + __file__ + "\\n")
        _log.flush()
except Exception:
    pass

import os
import threading
import json
import urllib.error
import urllib.parse
import urllib.request
import traceback
import unicodedata
from datetime import datetime

import arabic_reshaper
from bidi.algorithm import get_display

from kivy.app import App
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.core.text import LabelBase
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivy.uix.floatlayout import FloatLayout


def get_json(url, params, timeout=20):
    """Fetch a JSON response using only Python's standard library."""
    query = urllib.parse.urlencode(params)
    request_url = url + ("&" if "?" in url else "?") + query
    request = urllib.request.Request(
        request_url,
        headers={"User-Agent": "Weather-Pro-Android/3.2"}
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


# ------------------------------------------
# FONT
# ------------------------------------------

# اول فونت‌های همراه برنامه، سپس فونت‌های رایج اندروید بررسی می‌شوند.
# در صورت نیاز می‌توانید فایل فونت فارسی را کنار فایل py قرار دهید.
APP_DIR = os.path.dirname(os.path.abspath(__file__))
FONT_PATHS = [
    os.path.join(APP_DIR, "NotoNaskhArabic-Regular.ttf"),
    os.path.join(APP_DIR, "NotoSansArabic-Regular.ttf"),
    os.path.join(APP_DIR, "NotoNaskhArabicUI-Regular.ttf"),
    "/system/fonts/NotoNaskhArabicUI-Regular.ttf",
    "/system/fonts/NotoNaskhArabic-Regular.ttf",
    "/system/fonts/NotoSansArabic-Regular.ttf",
    "/system/fonts/NotoSansArabicUI-Regular.ttf",
    "/system/fonts/NotoSansArabic-VF.ttf",
    "/system/fonts/NotoNaskhArabicUI-VF.ttf",
    "/system/fonts/MiSansArabicVF.ttf",
    "/product/fonts/MiSansArabicVF.ttf",
    "/system/product/fonts/MiSansArabicVF.ttf",
    "/system/fonts/DroidNaskh-Regular.ttf",
]

FONT_NAME = "Roboto"
PERSIAN_FONT_FOUND = False
for font_path in FONT_PATHS:
    if not os.path.isfile(font_path):
        continue
    try:
        LabelBase.register(name="PersianFont", fn_regular=font_path)
        FONT_NAME = "PersianFont"
        PERSIAN_FONT_FOUND = True
        print("Persian font loaded:", font_path)
        break
    except Exception as font_error:
        print("Could not load font:", font_path, font_error)

if not PERSIAN_FONT_FOUND:
    print("WARNING: No Persian-capable font found. Add NotoNaskhArabic-Regular.ttf beside this script.")


# ------------------------------------------
# COLORS
# ------------------------------------------

BG = (0.965, 0.978, 0.995, 1)
WHITE = (1, 1, 1, 1)
DARK = (0.12, 0.17, 0.25, 1)
GRAY = (0.43, 0.48, 0.55, 1)
BLUE = (0.18, 0.48, 0.85, 1)
LIGHT_BLUE = (0.88, 0.94, 1, 1)
ORANGE = (0.96, 0.60, 0.20, 1)


# ------------------------------------------
# PERSIAN TEXT
# ------------------------------------------

def fa(text):
    text = str(text)

    try:
        reshaped = arabic_reshaper.reshape(text)
        return get_display(reshaped)
    except Exception:
        return text


def format_temperature(value):
    """Format API temperatures without degree symbols or unusual minus glyphs."""
    try:
        number = float(value)
        if number.is_integer():
            return str(int(number))
        return f"{number:.1f}"
    except (TypeError, ValueError):
        return str(value)


def make_label(text, size=16, color=DARK,
               height=dp(38), align="right", raw=False):

    label = Label(
        text=str(text) if raw else fa(text),
        font_name=FONT_NAME,
        font_size=dp(size),
        color=color,
        size_hint_y=None,
        height=height,
        halign=align,
        valign="middle"
    )

    label.bind(
        size=lambda instance, value:
        setattr(instance, "text_size", (value[0] - dp(12), None))
    )

    return label


# ------------------------------------------
# CARD
# ------------------------------------------

class Card(BoxLayout):
    """Transparent section container; deliberately draws no card or border."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.size_hint_y = None
        self.padding = [dp(4), dp(10), dp(4), dp(10)]
        self.spacing = dp(7)
        self.bind(minimum_height=self.setter("height"))


# ------------------------------------------
# TEMPERATURE CHART
# ------------------------------------------

class TemperatureChart(Widget):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.values = []

        self.bind(
            pos=self.draw_chart,
            size=self.draw_chart
        )

    def set_values(self, values):
        self.values = values
        self.draw_chart()

    def draw_chart(self, *args):

        self.canvas.clear()

        if len(self.values) < 2:
            return

        vals = [
            float(v) for v in self.values
            if v is not None
        ]

        if len(vals) < 2:
            return

        minimum = min(vals)
        maximum = max(vals)

        if maximum == minimum:
            maximum += 1

        left = self.x + dp(12)
        right = self.right - dp(12)
        bottom = self.y + dp(20)
        top = self.top - dp(20)

        width = right - left
        height = top - bottom

        points = []

        for i, value in enumerate(vals):

            x = left + width * i / (len(vals) - 1)

            y = bottom + (
                (value - minimum) /
                (maximum - minimum)
            ) * height

            points.extend([x, y])

        with self.canvas:
            Color(*BLUE)
            Line(
                points=points,
                width=dp(2.5),
                cap="round",
                joint="round"
            )


# ------------------------------------------
# MAIN APP
# ------------------------------------------

class WeatherProApp(App):

    def build(self):

        try:
            Window.clearcolor = BG

            self.city = "زاهدان"
            self.latitude = 29.4963
            self.longitude = 60.8629

            self.current_data = None

            self.root_layout = BoxLayout(
                orientation="vertical",
                padding=[dp(14), dp(10), dp(14), dp(8)],
                spacing=dp(8)
            )

            scroll = ScrollView(
                do_scroll_x=False,
                do_scroll_y=True
            )

            self.content = BoxLayout(
                orientation="vertical",
                size_hint_y=None,
                spacing=dp(16),
                padding=[dp(2), dp(6), dp(2), dp(18)]
            )

            self.content.bind(
                minimum_height=self.content.setter("height")
            )

            # HEADER

            self.content.add_widget(
                make_label(
                    "آب و هوای من",
                    25,
                    DARK,
                    dp(48)
                )
            )

            self.city_label = make_label(
                "شهر: زاهدان",
                17,
                BLUE,
                dp(35)
            )

            self.content.add_widget(self.city_label)

            # SEARCH

            search_row = BoxLayout(
                orientation="horizontal",
                size_hint_y=None,
                height=dp(48),
                spacing=dp(6)
            )

            # TextInput stores the city in normal Unicode order for geocoding.
            # SDL2 does not reliably shape RTL text in TextInput, so a Label
            # overlay renders the visual Persian form while the real input
            # remains responsible for keyboard input and editing.
            search_input_frame = FloatLayout(size_hint_x=0.72)

            self.city_input = TextInput(
                hint_text="",
                multiline=False,
                font_name=FONT_NAME,
                font_size=dp(15),
                size_hint=(1, 1),
                pos_hint={"x": 0, "y": 0},
                background_normal="",
                background_active="",
                background_color=(0.91, 0.94, 0.98, 1),
                foreground_color=(0, 0, 0, 0),
                cursor_color=(0, 0, 0, 0),
                selection_color=(0, 0, 0, 0),
                padding=[dp(10), dp(12)],
                halign="left"
            )
            search_input_frame.add_widget(self.city_input)

            self.city_display = Label(
                text=fa("نام شهر را وارد کنید"),
                font_name=FONT_NAME,
                font_size=dp(15),
                color=GRAY,
                size_hint=(1, 1),
                pos_hint={"x": 0, "y": 0},
                halign="right",
                valign="middle"
            )
            self.city_display.bind(
                size=lambda instance, value:
                setattr(instance, "text_size", (value[0] - dp(20), value[1]))
            )
            search_input_frame.add_widget(self.city_display)

            def update_city_display(instance, value):
                if value:
                    self.city_display.text = fa(value)
                    self.city_display.color = DARK
                else:
                    self.city_display.text = fa("نام شهر را وارد کنید")
                    self.city_display.color = GRAY
                # City search is a single-line field; keep new typing at its end.
                Clock.schedule_once(
                    lambda dt: setattr(
                        instance, "cursor", (len(instance.text), 0)
                    ), 0
                )

            self.city_input.bind(text=update_city_display)
            self.city_input.bind(
                focus=lambda instance, focused:
                setattr(instance, "cursor", (len(instance.text), 0))
                if focused else None
            )

            search_button = Button(
                text=fa("جستجو"),
                font_name=FONT_NAME,
                font_size=dp(15),
                size_hint_x=0.28,
                background_normal="",
                background_down="",
                background_color=BLUE
            )

            search_button.bind(
                on_release=self.search_city
            )

            self.city_input.bind(
                on_text_validate=self.search_city
            )

            search_row.add_widget(search_input_frame)
            search_row.add_widget(search_button)

            self.content.add_widget(search_row)
            # STATUS

            self.status_label = make_label(
                "در حال دریافت اطلاعات...",
                13,
                GRAY,
                dp(30)
            )

            self.content.add_widget(self.status_label)

            # CURRENT WEATHER CARD

            self.current_card = Card()

            self.current_card.add_widget(
                make_label("وضعیت فعلی هوا", 17, BLUE)
            )

            self.temp_label = make_label(
                "-- درجه",
                48,
                DARK,
                dp(75),
                "center"
            )

            self.current_card.add_widget(self.temp_label)

            self.condition_label = make_label(
                "در انتظار دریافت اطلاعات",
                17,
                DARK,
                dp(40),
                "center"
            )

            self.current_card.add_widget(self.condition_label)

            self.feels_label = make_label(
                "دمای احساسی: --",
                14,
                GRAY
            )

            self.current_card.add_widget(self.feels_label)

            self.content.add_widget(self.current_card)

            # HOURLY

            self.hourly_card = Card()

            self.hourly_card.add_widget(
                make_label("پیش‌بینی ساعتی", 17, BLUE)
            )

            self.hourly_scroll = ScrollView(
                do_scroll_x=True,
                do_scroll_y=False,
                size_hint_y=None,
                height=dp(125)
            )

            self.hourly_container = BoxLayout(
                orientation="horizontal",
                size_hint_x=None,
                size_hint_y=1,
                spacing=dp(8)
            )

            self.hourly_container.bind(
                minimum_width=self.hourly_container.setter("width")
            )

            self.hourly_scroll.add_widget(
                self.hourly_container
            )

            self.hourly_card.add_widget(
                self.hourly_scroll
            )

            self.content.add_widget(self.hourly_card)

            # CHART

            self.chart_card = Card()

            self.chart_card.add_widget(
                make_label("نمودار تغییرات دما", 17, BLUE)
            )

            self.chart = TemperatureChart(
                size_hint_y=None,
                height=dp(145)
            )

            self.chart_card.add_widget(self.chart)

            self.content.add_widget(self.chart_card)

            # METRICS

            self.metrics_card = Card()

            self.metrics_card.add_widget(
                make_label("جزئیات آب و هوا", 17, BLUE)
            )

            self.humidity_label = make_label("رطوبت: --")
            self.wind_label = make_label("سرعت باد: --")
            self.uv_label = make_label("شاخص فرابنفش: --")
            self.rain_label = make_label("احتمال بارش: --")
            self.sunrise_label = make_label("طلوع خورشید: --")
            self.sunset_label = make_label("غروب خورشید: --")

            for item in [
                self.humidity_label,
                self.wind_label,
                self.uv_label,
                self.rain_label,
                self.sunrise_label,
                self.sunset_label
            ]:
                self.metrics_card.add_widget(item)

            self.content.add_widget(self.metrics_card)

            # DAILY FORECAST

            self.daily_card = Card()

            self.daily_card.add_widget(
                make_label("پیش‌بینی هفت روز آینده", 17, BLUE)
            )

            self.daily_container = BoxLayout(
                orientation="vertical",
                size_hint_y=None,
                spacing=dp(5)
            )

            self.daily_container.bind(
                minimum_height=self.daily_container.setter("height")
            )

            self.daily_card.add_widget(
                self.daily_container
            )

            self.content.add_widget(self.daily_card)

            # FOOTER

            self.content.add_widget(
                make_label(
                    "اطلاعات هواشناسی از اپن‌متیو",
                    11,
                    GRAY,
                    dp(35),
                    "center"
                )
            )

            scroll.add_widget(self.content)
            self.root_layout.add_widget(scroll)

            Clock.schedule_once(
                lambda dt: self.fetch_weather(),
                1
            )

            return self.root_layout

        except Exception:
            error_text = traceback.format_exc()

            return Label(
                text="خطا در ساخت برنامه:\n" + error_text,
                color=(1, 0, 0, 1)
            )

    # --------------------------------------
    # SEARCH CITY
    # --------------------------------------

    def search_city(self, *args):

        city = unicodedata.normalize("NFC", self.city_input.text.strip())
        city = city.replace("ي", "ی").replace("ك", "ک")
        # متن ورودی را معکوس نکنید؛ ترتیب منطقی برای جستجوی Open-Meteo لازم است.

        if not city:
            self.status_label.text = fa(
                "لطفاً نام شهر را وارد کنید"
            )
            return

        self.status_label.text = fa(
            "در حال جستجوی شهر..."
        )

        threading.Thread(
            target=self.geocode_city,
            args=(city,),
            daemon=True
        ).start()


    def geocode_city(self, city):
        try:
            url = "https://geocoding-api.open-meteo.com/v1/search"

            params = {
                "name": city,
                "count": 1,
                "language": "fa",
                "format": "json"
            }

            results = get_json(url, params, timeout=15).get("results", [])

            if not results:
                params["language"] = "en"
                results = get_json(url, params, timeout=15).get("results", [])

            if not results:
                raise Exception("شهر پیدا نشد")

            place = results[0]

            latitude = place["latitude"]
            longitude = place["longitude"]

            city_name = place.get("name", city)
            country = place.get("country", "")

            display_name = city_name
            if country:
                display_name += "، " + country

            Clock.schedule_once(
                lambda dt: self.set_city(
                    display_name, latitude, longitude
                )
            )

        except Exception as error:
            message = str(error)
            Clock.schedule_once(
                lambda dt: self.show_error(message)
            )


    def set_city(self, city, latitude, longitude):

        self.city = city
        self.latitude = latitude
        self.longitude = longitude

        self.city_label.text = fa(
            "شهر: " + city
        )

        self.fetch_weather()

    # --------------------------------------
    # GET WEATHER
    # --------------------------------------

    def fetch_weather(self):
        self.status_label.text = fa("در حال دریافت اطلاعات هواشناسی...")
        latitude = self.latitude
        longitude = self.longitude

        threading.Thread(
            target=self.weather_worker,
            args=(latitude, longitude),
            daemon=True
        ).start()

    def weather_worker(self, latitude, longitude):
        try:
            url = "https://api.open-meteo.com/v1/forecast"
            params = {
                "latitude": latitude,
                "longitude": longitude,
                "current": (
                    "temperature_2m,relative_humidity_2m,"
                    "apparent_temperature,is_day,precipitation,"
                    "weather_code,wind_speed_10m,uv_index"
                ),
                "hourly": (
                    "temperature_2m,precipitation_probability,weather_code"
                ),
                "daily": (
                    "weather_code,temperature_2m_max,temperature_2m_min,"
                    "sunrise,sunset,uv_index_max,"
                    "precipitation_probability_max"
                ),
                "forecast_days": 7,
                "timezone": "auto"
            }

            data = get_json(url, params, timeout=30)

            if not isinstance(data, dict) or "current" not in data:
                raise ValueError("پاسخ هواشناسی ناقص است یا اطلاعات فعلی ندارد.")

            if "hourly" not in data or "daily" not in data:
                raise ValueError("اطلاعات پیش‌بینی ساعتی یا روزانه دریافت نشد.")

            Clock.schedule_once(lambda dt: self.show_weather(data))

        except urllib.error.HTTPError as error:
            message = f"خطای سرور هواشناسی: HTTP {error.code}"
            Clock.schedule_once(lambda dt: self.show_error(message))
        except urllib.error.URLError as error:
            reason = getattr(error, "reason", error)
            if isinstance(reason, (TimeoutError,)):
                message = "زمان اتصال به سرویس هواشناسی تمام شد."
            else:
                message = "اتصال به اینترنت یا سرویس هواشناسی برقرار نشد."
            Clock.schedule_once(lambda dt: self.show_error(message))
        except TimeoutError:
            message = "زمان اتصال به سرویس هواشناسی تمام شد."
            Clock.schedule_once(lambda dt: self.show_error(message))
        except Exception as error:
            message = str(error)
            Clock.schedule_once(lambda dt: self.show_error(message))

    # --------------------------------------
    # WEATHER DESCRIPTION
    # --------------------------------------

    def weather_description(self, code):
        descriptions = {
            0: "آسمان صاف",
            1: "عمدتاً صاف",
            2: "نیمه‌ابری",
            3: "تمام‌ابری",
            45: "مه‌آلود",
            48: "مه یخ‌زده",
            51: "نم‌نم باران خفیف",
            53: "نم‌نم باران متوسط",
            55: "نم‌نم باران شدید",
            56: "نم‌نم باران یخ‌زده خفیف",
            57: "نم‌نم باران یخ‌زده شدید",
            61: "باران خفیف",
            63: "باران متوسط",
            65: "باران شدید",
            66: "باران یخ‌زده خفیف",
            67: "باران یخ‌زده شدید",
            71: "برف خفیف",
            73: "برف متوسط",
            75: "برف شدید",
            77: "دانه‌های برف",
            80: "رگبار خفیف",
            81: "رگبار متوسط",
            82: "رگبار شدید",
            85: "رگبار برف خفیف",
            86: "رگبار برف شدید",
            95: "رعدوبرق",
            96: "رعدوبرق همراه تگرگ خفیف",
            99: "رعدوبرق همراه تگرگ شدید"
        }
        try:
            return descriptions.get(int(code), "وضعیت نامشخص")
        except (TypeError, ValueError):
            return "وضعیت نامشخص"

    # --------------------------------------
    # FORMAT HELPERS
    # --------------------------------------

    def format_time(self, value):
        try:
            return str(value).split("T")[1][:5]
        except (IndexError, TypeError, AttributeError):
            return "--:--"

    def format_date(self, value):
        try:
            dt = datetime.strptime(str(value), "%Y-%m-%d")
            names = [
                "دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه",
                "جمعه", "شنبه", "یکشنبه"
            ]
            return names[dt.weekday()]
        except (ValueError, TypeError):
            return str(value)

    @staticmethod
    def safe_value(values, index, default=None):
        try:
            value = values[index]
            return default if value is None else value
        except (IndexError, TypeError, KeyError):
            return default

    # --------------------------------------
    # SHOW WEATHER
    # --------------------------------------

    def show_weather(self, data):
        try:
            current = data.get("current", {})
            hourly = data.get("hourly", {})
            daily = data.get("daily", {})

            temperature = current.get("temperature_2m")
            if temperature is None:
                raise ValueError("دمای فعلی در پاسخ سرویس وجود ندارد.")

            self.temp_label.text = fa(f"{round(float(temperature))} درجه")

            code = current.get("weather_code")
            self.condition_label.text = fa(self.weather_description(code))

            feels = current.get("apparent_temperature")
            feels_value = (
                format_temperature(round(float(feels)))
                if feels is not None else "--"
            )
            # Shape the complete Persian sentence in one pass.
            # Avoid appending unshaped RTL text to an already-shaped prefix.
            self.feels_label.text = fa(
                f"دمای احساسی: {feels_value} درجه"
            )

            humidity = current.get("relative_humidity_2m")
            wind = current.get("wind_speed_10m")
            uv = current.get("uv_index")
            self.humidity_label.text = fa(
                f"رطوبت: {humidity} درصد" if humidity is not None else "رطوبت: --"
            )
            self.wind_label.text = fa(
                f"سرعت باد: {wind} کیلومتر بر ساعت"
                if wind is not None else "سرعت باد: --"
            )
            self.uv_label.text = fa(
                f"شاخص فرابنفش: {uv}" if uv is not None else "شاخص فرابنفش: --"
            )
            sunrise = self.safe_value(daily.get("sunrise", []), 0)
            sunset = self.safe_value(daily.get("sunset", []), 0)
            self.sunrise_label.text = fa(
                f"طلوع خورشید: {self.format_time(sunrise)}"
            )
            self.sunset_label.text = fa(
                f"غروب خورشید: {self.format_time(sunset)}"
            )

            # Hourly forecast: show the next 12 available hours.
            self.hourly_container.clear_widgets()
            times = hourly.get("time", [])
            temps = hourly.get("temperature_2m", [])
            probabilities = hourly.get("precipitation_probability", [])
            codes = hourly.get("weather_code", [])

            current_time = str(current.get("time", ""))
            start_index = 0
            if current_time in times:
                start_index = times.index(current_time)
            else:
                matching_index = next(
                    (i for i, item in enumerate(times) if str(item) >= current_time),
                    None
                )
                if matching_index is not None:
                    start_index = matching_index
                elif times:
                    start_index = len(times) - 1

            current_rain_probability = self.safe_value(
                probabilities, start_index
            )
            self.rain_label.text = fa(
                f"احتمال بارش: {current_rain_probability} درصد"
                if current_rain_probability is not None
                else "احتمال بارش: --"
            )

            chart_values = []
            end_index = min(start_index + 12, len(times))
            for i in range(start_index, end_index):
                temp = self.safe_value(temps, i)
                if temp is None:
                    continue
                chart_values.append(temp)

                card = Card(
                    size_hint=(None, None),
                    width=dp(105),
                    height=dp(112),
                    padding=dp(7),
                    spacing=dp(3)
                )
                card.add_widget(make_label(
                    self.format_time(times[i]), 12, BLUE, dp(25), "center"
                ))
                card.add_widget(make_label(
                    f"{round(float(temp))} درجه", 19, DARK, dp(30), "center"
                ))
                card.add_widget(make_label(
                    self.weather_description(self.safe_value(codes, i)),
                    10, GRAY, dp(25), "center"
                ))
                probability = self.safe_value(probabilities, i)
                card.add_widget(make_label(
                    f"بارش: {probability} درصد" if probability is not None else "بارش: --",
                    10, GRAY, dp(20), "center"
                ))
                self.hourly_container.add_widget(card)

            self.chart.set_values(chart_values)

            # Seven-day forecast.
            self.daily_container.clear_widgets()
            dates = daily.get("time", [])
            max_temps = daily.get("temperature_2m_max", [])
            min_temps = daily.get("temperature_2m_min", [])
            daily_codes = daily.get("weather_code", [])
            rain_max = daily.get("precipitation_probability_max", [])

            for i, date_value in enumerate(dates[:7]):
                max_temp = format_temperature(
                    self.safe_value(max_temps, i, "--")
                )
                min_temp = format_temperature(
                    self.safe_value(min_temps, i, "--")
                )
                day_code = self.safe_value(daily_codes, i)
                rain_chance = self.safe_value(rain_max, i)

                row = BoxLayout(
                    orientation="horizontal",
                    size_hint_y=None,
                    height=dp(52),
                    spacing=dp(4)
                )
                row.add_widget(make_label(
                    self.format_date(date_value), 12, DARK, dp(48)
                ))
                row.add_widget(make_label(
                    self.weather_description(day_code), 11, GRAY, dp(48)
                ))

                # Keep Persian unit and numeric values in separate labels.
                # This avoids mixed RTL/LTR line wrapping and missing-glyph boxes.
                temperature_box = BoxLayout(
                    orientation="vertical",
                    size_hint_y=None,
                    height=dp(48),
                    spacing=0
                )
                temperature_box.add_widget(make_label(
                    "درجه", 10, BLUE, dp(20), "center"
                ))
                temperature_box.add_widget(make_label(
                    f"{max_temp} / {min_temp}",
                    12, BLUE, dp(26), "center", raw=True
                ))
                row.add_widget(temperature_box)

                row.add_widget(make_label(
                    f"{rain_chance} درصد" if rain_chance is not None else "--",
                    11, GRAY, dp(48), "center"
                ))
                self.daily_container.add_widget(row)

            self.current_data = data
            self.status_label.text = fa(
                "اطلاعات هواشناسی با موفقیت به‌روزرسانی شد"
            )

        except Exception as error:
            self.show_error(str(error))

    # --------------------------------------
    # ERROR DISPLAY
    # --------------------------------------

    def show_error(self, message):
        self.status_label.text = fa(
            "خطا در دریافت اطلاعات. اتصال اینترنت و نام شهر را بررسی کنید."
        )
        print("WEATHER ERROR:", message)
        traceback.print_exc()


# ------------------------------------------
# RUN APP
# ------------------------------------------

if __name__ == "__main__":

    try:
        with open(CRASH_LOG, "a", encoding="utf-8") as _log:
            _log.write("Starting Kivy application...\\n")
            _log.flush()
        WeatherProApp().run()

    except BaseException:
        _error_text = traceback.format_exc()
        try:
            with open(CRASH_LOG, "a", encoding="utf-8") as _log:
                _log.write("\\n===== ERROR WHILE RUNNING APP =====\\n")
                _log.write(_error_text)
                _log.flush()
        except Exception:
            pass
        print(_error_text)
