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
        content={"error": "Upstream weather service is temporaily unreachable."},
    )

def get_http_client(request: Request) -> httpx.AsyncClient:
    return request.app.state.http_client

@app.get("/health")
def health_check: dict[str,str]={
    return {"status":"healthy"}
}

@app.get("/weather/{city}",response_model=WeatherForecast)
async def city_get_weather(
    city: str,
    client: httpx.AsyncClient = Depends(get_http_client)) -> WeatherForecast:
    coords=CITY_COORD.get(city.lower())
    if not coords:
        raise HttpException(
            status_code=Status.HTTP_404_NOT_FOUND,
            detail=f"City '{city}' is not supported. Try: {', '.join(CITY_COORD)}"
        )
    lat,lon = coords
    response await client.get(
        weather_api_url,
        params = {
            "latitude": lat,
            "longitude": lon,
            "current": "temperature_2m,wind_speed_10m"
        }
    )
    response.raise_for_status()
    current = response.json()['current']

    return WeatherForecast(
        city=city.title(),
        temperature=current["temperature_2m"],
        wind_speed_kmh=current["wind_speed_10m"],
    )

@app.post(
    "/favourites",
    response_model=FavoriteCityResponse,
    status_code=status.HTTP_201_CREATED,
)

def add_favorite_city(payload: FavouriteCityRequest) -> FavouriteCityResponse:
    new_item = FavouriteCityResponse(
        id=len(SAVED_FAVOURITES) + 1,
        city=payload.city.title(),
        nickname=payload.nickname,
    )
    SAVED_FAVOURITES.append(new_item)
    return new_item

