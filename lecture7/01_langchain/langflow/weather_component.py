"""Weather Forecast — a Langflow custom component.

Lecture 7 · FH Technikum Wien — the same tool as tools/weather_tool.py,
written as a Langflow component. Paste it into a Custom Component node
(Code button) and switch the node to Tool Mode:

    inputs with tool_mode=True  → the tool's parameters (like @tool's arguments)
    description                 → the tool's description (like the docstring)
    the output's method name    → the tool's name the agent calls
"""

import requests

from lfx.custom.custom_component.component import Component
from lfx.io import IntInput, MessageTextInput, Output
from lfx.schema.data import Data


class WeatherForecast(Component):
    display_name = "Weather Forecast"
    description = "Current weather and a daily forecast for a city (Open-Meteo, no API key)."
    icon = "cloud-sun"

    inputs = [
        MessageTextInput(name="location", display_name="Location",
                         info="City or region, e.g. 'Vienna'", tool_mode=True),
        IntInput(name="days", display_name="Days", value=3,
                 info="Number of forecast days (1-7)", tool_mode=True),
    ]
    outputs = [Output(display_name="Forecast", name="forecast", method="get_weather_forecast")]

    def get_weather_forecast(self) -> Data:
        geo = requests.get("https://geocoding-api.open-meteo.com/v1/search",
                           params={"name": self.location, "count": 1}, timeout=10).json()
        if not geo.get("results"):
            return Data(data={"error": f"Could not find location {self.location!r}"})
        place = geo["results"][0]
        days = max(1, min(int(self.days or 3), 7))
        wx = requests.get("https://api.open-meteo.com/v1/forecast", params={
            "latitude": place["latitude"], "longitude": place["longitude"],
            "current": "temperature_2m,weather_code,wind_speed_10m",
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,weather_code",
            "forecast_days": days, "timezone": "auto"}, timeout=10).json()
        return Data(data={"location": f"{place['name']}, {place.get('country', '')}",
                          "current": wx["current"], "daily": wx["daily"]})
