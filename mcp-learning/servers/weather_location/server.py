from fastmcp import FastMCP
import requests
import json
from datetime import datetime
from typing import List, Optional

mcp = FastMCP("Weather & Location Service")

# Mock data for demonstration (in real use, you'd use real APIs)
MOCK_WEATHER_DATA = {
    "new york": {"temp": 22, "condition": "sunny", "humidity": 65},
    "london": {"temp": 15, "condition": "cloudy", "humidity": 80},
    "tokyo": {"temp": 18, "condition": "rainy", "humidity": 75}
}

MOCK_LOCATION_DATA = {
    "new york": {"country": "USA", "latitude": 40.7128, "longitude": -74.0060},
    "london": {"country": "UK", "latitude": 51.5074, "longitude": -0.1278},
    "tokyo": {"country": "Japan", "latitude": 35.6762, "longitude": 139.6503}
}

# ===== TOOLS =====
@mcp.tool()
def get_weather(city: str) -> str:
    """Get current weather for a city."""
    city_lower = city.lower()
    if city_lower in MOCK_WEATHER_DATA:
        weather = MOCK_WEATHER_DATA[city_lower]
        return f"Weather in {city.title()}: {weather['temp']}°C, {weather['condition']}, humidity {weather['humidity']}%"
    else:
        return f"Weather data not available for {city}"

@mcp.tool()
def get_location_info(city: str) -> str:
    """Get geographic information for a city."""
    city_lower = city.lower()
    if city_lower in MOCK_LOCATION_DATA:
        location = MOCK_LOCATION_DATA[city_lower]
        return f"Location of {city.title()}: {location['country']} (Lat: {location['latitude']}, Lon: {location['longitude']})"
    else:
        return f"Location data not available for {city}"

@mcp.tool()
def compare_cities(city1: str, city2: str) -> str:
    """Compare weather between two cities."""
    weather1 = MOCK_WEATHER_DATA.get(city1.lower(), {})
    weather2 = MOCK_WEATHER_DATA.get(city2.lower(), {})
    
    if not weather1 or not weather2:
        return "Could not compare - one or both cities not found."
    
    temp_diff = weather1['temp'] - weather2['temp']
    comparison = "warmer" if temp_diff > 0 else "cooler"
    
    return f"{city1.title()} is {abs(temp_diff)}°C {comparison} than {city2.title()}"

# ===== RESOURCES =====
# Static resources
@mcp.resource("info://service")
def get_service_info() -> str:
    """Get information about this weather service."""
    return "Weather & Location Service v2.0\nProvides weather and geographic data for major cities."

@mcp.resource("data://supported_cities")
def get_supported_cities() -> str:
    """List all cities supported by this service."""
    cities = list(MOCK_WEATHER_DATA.keys())
    return f"Supported cities: {', '.join(city.title() for city in cities)}"

# Resource template for dynamic city data
@mcp.resource("weather://{city}")
def get_city_weather_resource(city: str) -> str:
    """Get weather data for a city as a resource."""
    city_lower = city.lower()
    if city_lower in MOCK_WEATHER_DATA:
        weather = MOCK_WEATHER_DATA[city_lower]
        return json.dumps({
            "city": city.title(),
            "temperature": weather['temp'],
            "condition": weather['condition'],
            "humidity": weather['humidity'],
            "timestamp": datetime.now().isoformat()
        }, indent=2)
    else:
        return f"Weather data not available for {city}"

# ===== PROMPTS =====
@mcp.prompt()
def weather_analysis_prompt(city: str) -> str:
    """Analyze weather conditions and suggest activities."""
    return f"""Please analyze the weather in {city} and suggest appropriate activities.

Consider:
- Temperature conditions
- Weather type (sunny, rainy, etc.)
- Humidity levels

Provide:
1. Activity recommendations
2. Clothing suggestions
3. Any weather warnings or considerations"""

@mcp.prompt()
def travel_planning_prompt(city1: str, city2: str) -> str:
    """Help plan travel between two cities considering weather."""
    return f"""Help plan travel from {city1} to {city2} considering weather differences.

Compare:
- Temperature variations
- Weather conditions
- Any climate considerations

Provide:
1. Packing recommendations
2. Travel timing suggestions
3. Climate adaptation tips"""

if __name__ == "__main__":
    mcp.run(transport="stdio")