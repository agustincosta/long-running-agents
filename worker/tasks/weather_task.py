"""Weather tool task with simulated delay."""

import logging
import random
import time
from typing import Any

from worker.celery_app import celery_app

from .base import BaseToolTask

logger = logging.getLogger(__name__)


@celery_app.task(base=BaseToolTask, bind=True, name="tools.weather")
def weather_task(
    self,
    tool_call_id: str,
    location: str,
    units: str = "celsius",
) -> dict[str, Any]:
    """
    Simulated weather tool that returns weather data for a location.

    Simulates a 2-10 second delay to represent an external API call.
    """
    logger.info(f"Starting weather task for location={location}, units={units}")

    # Simulate API latency (2-10 seconds)
    delay = random.uniform(2, 10)
    time.sleep(delay)

    # Simulated weather data
    weather_conditions = ["sunny", "cloudy", "rainy", "partly cloudy", "stormy"]
    condition = random.choice(weather_conditions)

    if units == "celsius":
        temp = random.randint(-10, 35)
        temp_str = f"{temp}°C"
    else:
        temp = random.randint(14, 95)
        temp_str = f"{temp}°F"

    humidity = random.randint(30, 90)
    wind_speed = random.randint(0, 30)

    result = {
        "location": location,
        "temperature": temp_str,
        "condition": condition,
        "humidity": f"{humidity}%",
        "wind_speed": f"{wind_speed} km/h",
        "units": units,
    }

    logger.info(f"Weather task completed for location={location}: {result}")
    return result
