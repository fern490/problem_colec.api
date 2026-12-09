# http://127.0.0.1:8000/localizacion?lat=-34.628105922161396&lon=-58.38146434725964

from contextlib import asynccontextmanager
from typing import Optional
 
from fastapi import FastAPI, Query
from pydantic import BaseModel
 
import database
import geolocalizacion
 
 
@asynccontextmanager
async def lifespan(app: FastAPI):
    database.crear_tablas()  # crea paradas.db y la tabla si todavía no existen
    yield
 
 
app = FastAPI(title="API de paradas de colectivo", lifespan=lifespan)
 
 
class Ubicacion(BaseModel):
    latitud: float
    longitud: float
    calle: Optional[str]
    altura: Optional[int]
    avenida_cruce: Optional[str]
 
 
class Parada(BaseModel):
    id: int
    linea: str
    calle: str
    altura: Optional[int]
    avenida_cruce: Optional[str]
    latitud: float
    longitud: float
    distancia_metros: float
 
 
class RespuestaLocalizacion(BaseModel):
    ubicacion: Ubicacion
    parada: Optional[Parada]
 
 
@app.get("/")
async def inicio():
    return {"estado": "OK"}
 
 
@app.get("/localizacion", response_model=RespuestaLocalizacion)
def localizacion(
    lat: float = Query(..., ge=-90, le=90, description="Latitud, por ejemplo -34.6289"),
    lon: float = Query(..., ge=-180, le=180, description="Longitud, por ejemplo -58.3814"),
):
    """Recibe la ubicación actual (lat, lon) y devuelve la calle, la altura y,
    si hay una parada a 15 metros o menos, los datos de esa parada."""
    calle, altura = geolocalizacion.obtener_calle_y_altura(lat, lon)
    parada = geolocalizacion.buscar_parada_cercana(lat, lon)
 
    return {
        "ubicacion": {
            "latitud": lat,
            "longitud": lon,
            "calle": calle,
            "altura": altura,
            # Nominatim no informa con qué calle corta; lo tomamos de la parada guardada.
            "avenida_cruce": parada["avenida_cruce"] if parada else None,
        },
        "parada": parada,
    }
 