import os

from fastapi import FastAPI

from fastapi.middleware.cors import CORSMiddleware

from backend.app import database  # noqa: F401  (carga backend/.env)
from backend.app.routers.reglas import router as reglas_router
from backend.app.routers.reglas_acciones import router as acciones_router
from backend.app.routers.reglas_condiciones import router as condiciones_router
from backend.app.routers.variables import router as variables_router


app = FastAPI(
    title="Wellix",
    version="0.1.0"
)

# Origenes del frontend permitidos. En otros ambientes se define CORS_ORIGINS en
# backend/.env, separados por coma (ej.: https://wellix.miempresa.com).
ORIGENES_POR_DEFECTO = (
    "http://localhost:5173,http://127.0.0.1:5173,"
    "http://localhost:3000,http://127.0.0.1:3000"
)
origenes = [
    o.strip()
    for o in os.getenv("CORS_ORIGINS", ORIGENES_POR_DEFECTO).split(",")
    if o.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origenes,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Registrar routers
app.include_router(variables_router)
app.include_router(reglas_router)
app.include_router(condiciones_router)
app.include_router(acciones_router)


@app.get("/health", tags=["Health"])
def health():

    return {
        "status": "ok",
        "application": "Wellix"
    }