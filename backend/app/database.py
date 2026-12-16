import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL


# Cargar configuración según el entorno
env_file = os.getenv("APP_ENV_FILE")

if env_file:
    # Producción: archivo externo al release
    load_dotenv(env_file, override=False)
else:
    # Desarrollo: archivo .env del backend
    load_dotenv(
        Path(__file__).resolve().parents[1] / ".env",
        override=False
    )



DB_SERVER = os.getenv("DB_SERVER")
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_DRIVER = os.getenv("DB_DRIVER")


# Validar que existan las variables necesarias
required_variables = {
    "DB_SERVER": DB_SERVER,
    "DB_NAME": DB_NAME,
    "DB_USER": DB_USER,
    "DB_PASSWORD": DB_PASSWORD,
    "DB_DRIVER": DB_DRIVER,
}

missing_variables = [
    name
    for name, value in required_variables.items()
    if not value
]

if missing_variables:
    raise ValueError(
        "Faltan variables en backend/.env: "
        + ", ".join(missing_variables)
    )


# Construir URL de conexión a SQL Server
connection_url = URL.create(
    "mssql+pyodbc",
    username=DB_USER,
    password=DB_PASSWORD,
    host=DB_SERVER,
    database=DB_NAME,
    query={
        "driver": DB_DRIVER,
        "Encrypt": "yes",
        "TrustServerCertificate": "yes",
    },
)


# Motor de conexión reutilizable por FastAPI
engine = create_engine(
    connection_url,
    pool_pre_ping=True
)