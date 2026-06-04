import hashlib
from datetime import datetime, timedelta

CONDITIONS = [
    ("01d", "Clear Sky"),
    ("02d", "Partly Cloudy"),
    ("03d", "Cloudy"),
    ("04d", "Overcast"),
    ("10d", "Light Rain"),
]


def _seed(city):
    return int(hashlib.md5(city.lower().encode()).hexdigest()[:8], 16)


def _icon_url(icon_code):
    return f"https://openweathermap.org/img/wn/{icon_code}@2x.png"


def get_demo_weather(city_query):
    """Sample weather data when no live API key is configured."""
    city_clean = city_query.split(",")[0].strip()
    city_display = city_clean.title()
    seed = _seed(city_query)

    if "usilampatti" in city_query.lower():
        city_display = "Usilampatti"
        country = "IN"
        base_temp = 34
        humidity = 62
        wind = 3.2
        pressure = 1008
        icon, description = "02d", "Partly Cloudy"
        forecast_conditions = [
            ("02d", "Partly Cloudy"),
            ("01d", "Clear Sky"),
            ("03d", "Cloudy"),
            ("02d", "Partly Cloudy"),
            ("10d", "Light Rain"),
        ]
    else:
        country = "IN" if ",in" in city_query.lower() else ""
        base_temp = 26 + (seed % 14)
        humidity = 45 + (seed % 40)
        wind = round(1.5 + (seed % 50) / 10, 1)
        pressure = 1005 + (seed % 20)
        icon, description = CONDITIONS[seed % len(CONDITIONS)]
        forecast_conditions = CONDITIONS

    today = datetime.now().date()
    forecast = []
    for i in range(5):
        day = today + timedelta(days=i)
        day_seed = seed + i * 7
        t_max = base_temp + (day_seed % 5) - 2
        t_min = t_max - (4 + day_seed % 3)
        f_icon, f_desc = forecast_conditions[(seed + i) % len(forecast_conditions)]

        forecast.append({
            "date": day.strftime("%Y-%m-%d"),
            "day_name": day.strftime("%a"),
            "temp_min": t_min,
            "temp_max": t_max,
            "humidity": max(30, min(95, humidity + (day_seed % 10) - 5)),
            "description": f_desc,
            "icon": f_icon,
            "icon_url": _icon_url(f_icon),
        })

    return {
        "city": city_display,
        "country": country,
        "temperature": base_temp,
        "feels_like": base_temp + 2,
        "humidity": humidity,
        "wind_speed": wind,
        "pressure": pressure,
        "description": description,
        "icon": icon,
        "icon_url": _icon_url(icon),
        "forecast": forecast,
        "demo": True,
        "demo_message": (
            "Showing sample data. For live weather, add your OpenWeatherMap API key "
            "to the .env file (OPENWEATHER_API_KEY=...) and restart the server."
        ),
    }
