import os 
import httpx 
from dotenv import load_dotenv 

load_dotenv() 

API_KEY = os.getenv("WEATHER_API_KEY") 
BASE_URL= "http://api.weatherapi.com/v1/current.json"  

async def get_weather_info(city:str) ->dict : 
    params = {
        "key":API_KEY, 
        "q":city, 
        "aqi": "no"
    }  
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.get(BASE_URL, params=params)

    response.raise_for_status()

    return response.json()