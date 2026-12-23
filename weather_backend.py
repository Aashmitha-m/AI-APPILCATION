# Agriculture Weather Alert System - unified backend
# In Google Colab, run this first in its own cell:
#   !pip install flask flask-cors requests pyngrok

import threading
from getpass import getpass

import requests
from flask import Flask, jsonify, request
from flask_cors import CORS
from pyngrok import conf, ngrok
from werkzeug.serving import make_server

PORT = 5000
GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

app = Flask(__name__)
CORS(app)


def error(message, status):
    return jsonify({"success": False, "error": message}), status


def make_alerts(temperature, rain, wind):
    alerts = []
    if rain is not None and rain >= 60:
        alerts.append({"type": "Rain Alert",
                       "message": "High chance of rain. Avoid pesticide spraying."})
    if temperature is not None and temperature >= 38:
        alerts.append({"type": "Heat Alert",
                       "message": "High temperature expected. Monitor crop water needs."})
    if wind is not None and wind >= 40:
        alerts.append({"type": "Wind Alert",
                       "message": "Strong winds expected. Check crop supports."})
    if not alerts:
        alerts.append({"type": "Normal Weather",
                       "message": "No major weather warning detected."})
    return alerts


@app.route("/")
def home():
    return jsonify({"message": "Weather Agriculture Backend is Running!"})


@app.route("/weather", methods=["GET"])
def get_weather():
    city = request.args.get("city", "Vizianagaram").strip()
    farmer = request.args.get("farmer", "").strip()

    if not city:
        return error("Please enter a village name", 400)

    try:
        # 1. Find the location
        geo = requests.get(GEO_URL, params={
            "name": city, "count": 1, "language": "en",
            "format": "json", "countryCode": "IN"
        }, timeout=20)
        geo.raise_for_status()
        places = geo.json().get("results", [])

        if not places:
            return error("Location not found", 404)

        place = places[0]

        # 2. Get the forecast
        forecast = requests.get(WEATHER_URL, params={
            "latitude": place["latitude"],
            "longitude": place["longitude"],
            "daily": "temperature_2m_max,precipitation_probability_max,wind_speed_10m_max",
            "forecast_days": 3,
            "timezone": "auto"
        }, timeout=20)
        forecast.raise_for_status()
        daily = forecast.json()["daily"]

        # 3. Index 1 = tomorrow
        date = daily["time"][1]
        temperature = daily["temperature_2m_max"][1]
        rain = daily["precipitation_probability_max"][1]
        wind = daily["wind_speed_10m_max"][1]

        return jsonify({
            "success": True,
            "farmer": farmer,
            "village": place["name"],
            "date": date,
            "temperature": temperature,
            "rain_probability": rain,
            "wind_speed": wind,
            "agricultural_alerts": make_alerts(temperature, rain, wind)
        })

    except requests.exceptions.Timeout:
        return error("Weather API timed out. Try again.", 504)
    except requests.exceptions.RequestException:
        return error("Unable to connect to weather service.", 503)
    except (ValueError, KeyError, IndexError, TypeError):
        return error("Invalid weather data received.", 502)


def start():
    global http_server

    # Stop the previous server and tunnel if this cell is run again
    if "http_server" in globals():
        http_server.shutdown()
        http_server.server_close()
    ngrok.kill()

    token = getpass("Paste your ngrok authtoken: ").strip()
    conf.get_default().auth_token = token

    http_server = make_server("0.0.0.0", PORT, app, threaded=True)
    threading.Thread(target=http_server.serve_forever, daemon=True).start()

    public_url = ngrok.connect(PORT).public_url
    print("Backend URL:", public_url)
    print("Weather API:", public_url + "/weather?city=Vizianagaram")


if __name__ == "__main__":
    start()
    # Colab keeps running by itself. As a normal script, wait here.
    try:
        get_ipython()
    except NameError:
        threading.Event().wait()
