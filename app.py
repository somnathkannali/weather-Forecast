from datetime import datetime

import mysql.connector
import requests
from flask import Flask, jsonify, render_template, request
from mysql.connector import Error

from config import Config
from demo_weather import get_demo_weather

app = Flask(__name__)
app.config.from_object(Config)


def get_db_connection():
    try:
        return mysql.connector.connect(
            host=app.config["MYSQL_HOST"],
            user=app.config["MYSQL_USER"],
            password=app.config["MYSQL_PASSWORD"],
            database=app.config["MYSQL_DATABASE"],
            port=app.config["MYSQL_PORT"],
        )
    except Error:
        return None


def weather_icon_url(icon_code):
    return f"https://openweathermap.org/img/wn/{icon_code}@2x.png"


PLACEHOLDER_API_KEYS = {
    "",
    "your_openweathermap_api_key",
    "your_key_here",
    "your_api_key",
}


def is_valid_api_key(key):
    if not key or key.strip() in PLACEHOLDER_API_KEYS:
        return False
    return len(key.strip()) >= 20


def parse_api_error(response):
    try:
        data = response.json()
        return data.get("message", "Weather service error")
    except ValueError:
        return "Weather service error"


def fetch_openweather(city, api_key):
    base_url = "https://api.openweathermap.org/data/2.5"
    params = {"q": city, "appid": api_key, "units": "metric"}

    current_res = requests.get(f"{base_url}/weather", params=params, timeout=10)
    if current_res.status_code == 404 and "," not in city:
        params["q"] = f"{city},IN"
        current_res = requests.get(f"{base_url}/weather", params=params, timeout=10)

    forecast_res = requests.get(f"{base_url}/forecast", params=params, timeout=10)
    return current_res, forecast_res


def aggregate_forecast(forecast_list):
    daily = {}
    for entry in forecast_list:
        date_key = entry["dt_txt"].split(" ")[0]
        if date_key not in daily:
            daily[date_key] = {
                "date": date_key,
                "temp_min": entry["main"]["temp_min"],
                "temp_max": entry["main"]["temp_max"],
                "humidity": entry["main"]["humidity"],
                "description": entry["weather"][0]["description"],
                "icon": entry["weather"][0]["icon"],
            }
        else:
            day = daily[date_key]
            day["temp_min"] = min(day["temp_min"], entry["main"]["temp_min"])
            day["temp_max"] = max(day["temp_max"], entry["main"]["temp_max"])

    sorted_days = sorted(daily.values(), key=lambda d: d["date"])
    return sorted_days[:5]


@app.route("/")
def home():
    return render_template("home.html", active_page="home")


@app.route("/weather")
def weather():
    return render_template("weather.html", active_page="weather")


@app.route("/about")
def about():
    return render_template("about.html", active_page="about")


@app.route("/api/weather")
def get_weather():
    city = request.args.get("city", "").strip()
    if not city:
        return jsonify({"error": "City name is required"}), 400

    api_key = app.config["OPENWEATHER_API_KEY"]

    if not is_valid_api_key(api_key):
        data = get_demo_weather(city)
        save_search_history(data["city"])
        return jsonify(data)

    try:
        current_res, forecast_res = fetch_openweather(city, api_key.strip())
    except requests.RequestException:
        return jsonify({"error": "Failed to reach weather service"}), 502

    if current_res.status_code == 401:
        data = get_demo_weather(city)
        data["demo_message"] = (
            "API key invalid or not active yet. Showing sample data. "
            "Check OPENWEATHER_API_KEY in .env (new keys may take up to 2 hours)."
        )
        save_search_history(data["city"])
        return jsonify(data)

    if current_res.status_code == 404:
        return jsonify({
            "error": (
                f'City "{city}" not found. Try adding country code '
                f'(e.g. "{city},IN" for India).'
            ),
        }), 404

    if not current_res.ok:
        return jsonify({
            "error": parse_api_error(current_res),
        }), current_res.status_code

    current = current_res.json()
    forecast_days = []

    if forecast_res.ok:
        forecast_data = forecast_res.json()
        forecast_days = aggregate_forecast(forecast_data.get("list", []))

    city_name = current["name"]
    country = current["sys"].get("country", "")
    weather = current["weather"][0]

    response = {
        "city": city_name,
        "country": country,
        "temperature": round(current["main"]["temp"]),
        "feels_like": round(current["main"]["feels_like"]),
        "humidity": current["main"]["humidity"],
        "wind_speed": current["wind"]["speed"],
        "pressure": current["main"]["pressure"],
        "description": weather["description"].title(),
        "icon": weather["icon"],
        "icon_url": weather_icon_url(weather["icon"]),
        "forecast": [
            {
                "date": day["date"],
                "day_name": datetime.strptime(day["date"], "%Y-%m-%d").strftime("%a"),
                "temp_min": round(day["temp_min"]),
                "temp_max": round(day["temp_max"]),
                "humidity": day["humidity"],
                "description": day["description"].title(),
                "icon": day["icon"],
                "icon_url": weather_icon_url(day["icon"]),
            }
            for day in forecast_days
        ],
    }

    save_search_history(city_name)
    return jsonify(response)


def save_search_history(city_name, user_id=None):
    conn = get_db_connection()
    if conn is None:
        return

    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO Search_History (user_id, city_name) VALUES (%s, %s)",
            (user_id, city_name),
        )
        conn.commit()
        cursor.close()
    except Error:
        pass
    finally:
        conn.close()


@app.route("/api/history")
def get_search_history():
    conn = get_db_connection()
    if conn is None:
        return jsonify({"history": []})

    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT city_name, search_time
            FROM Search_History
            ORDER BY search_time DESC
            LIMIT 10
            """
        )
        rows = cursor.fetchall()
        cursor.close()

        seen = set()
        history = []
        for row in rows:
            city = row["city_name"]
            if city.lower() not in seen:
                seen.add(city.lower())
                history.append(
                    {
                        "city": city,
                        "search_time": row["search_time"].strftime("%Y-%m-%d %H:%M"),
                    }
                )

        return jsonify({"history": history[:8]})
    except Error:
        return jsonify({"history": []})
    finally:
        conn.close()


@app.route("/api/health")
def health():
    db_ok = get_db_connection() is not None
    api_ok = is_valid_api_key(app.config["OPENWEATHER_API_KEY"])
    return jsonify({
        "database": db_ok,
        "weather_api": api_ok,
        "demo_mode": not api_ok,
    })


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
