from contextlib import asynccontextmanager
import os
import time
import httpx
from dotenv import python-dotenv
from fastapi import Depends,FastApi,HttpException,Request,Status
from fastapi.responses import JsonResponse
from app.schemas import FavouriteCityRequest, FavouriteCityResponse, WeatherForecast

load_dotenv()

weather_api_url=os.getenv("weather_api","https://api.open-meteo.com/v1/forecast")

CITY_COORD: dict[str,tuple[float,float]] = {
    "hyderabad": (17.38, 78.48),
    "delhi": (28.61, 77.20),
    "tokyo": (35.68, 139.69),
    "london": (51.50, -0.12)
}

SAVED_FAVOURITES: list[FavouriteCityResponse] = []

#startup and shutdown

@asynccontextmanager
async def lifespan(app:FastApi):
    app.state.http_client = httpx.AsyncClient(timeout=5.0)
    yield
    await app.state.http_client.aclose()

app= FastApi(
    title=os.geteenv("app_name","student weather api"),
    lifespan=lifespan
)

@app.middleware("http")
async def add_process_time_header(request: Request,call_next):
    start = time.perf_counter()
    response = await call_next(request)
    duartion_ms = round((time.perf_counter()-start) * 1000, 2)
    response.headers["X-Process-Time-Ms"] = str(duartion_ms)
    return response

@app.exception_handler(httpx.HTTPError)
async def external_api_error_handler(request: Request,exc: httpx.HTTPError):
    return JsonResponse(
        status_code=Status.HTTP_505_BAD_GATEWAY,
        content={"error": "Upstream weather service is temporaily unreachable."}

    )



