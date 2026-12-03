from pydantic import BaseModel,Field

class WeatherForecast(BaseModel):
    city: str
    tempeature: float
    wind_speed_kmh: float

class FavouriteCityRequest(BaseModel):
    city: str = Field(min_length=2,max_length=50)
    nickname : str = Field(default="Home",max_length=30)


class FavouriteCityResponse(FavouriteCityRequest):
    id: int
    

