"""API FastAPI de la Brújula de Oportunidades EC y página estática.

CÓMO EJECUTAR EL PROGRAMA (desde la carpeta EduConnection, en PowerShell)

1. Crear el entorno virtual (solo la primera vez):
       python -m venv .venv

2. Instalar las dependencias dentro del entorno virtual (solo la primera vez):
       .\\.venv\\Scripts\\python.exe -m pip install -r requirements.txt

3. Iniciar el servidor:
       .\\.venv\\Scripts\\python.exe -m uvicorn app.main:app --reload

4. Abrir en el navegador:
       http://localhost:8000
   Documentación de la API (Swagger): http://localhost:8000/docs

Para detener el servidor presiona Ctrl+C.
Si prefieres activar el entorno: .\\.venv\\Scripts\\Activate.ps1 y luego
   python -m uvicorn app.main:app --reload
"""
from pathlib import Path

from fastapi import FastAPI, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import analisis

RAIZ = Path(__file__).resolve().parent.parent
CARPETA_WEB = RAIZ / "web"

app = FastAPI(
    title="Brújula de Oportunidades EC",
    description="Consolida programas y convocatorias internacionales y calcula su costo real "
                "para estudiantes universitarios ecuatorianos (lógica del notebook del proyecto).",
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory=CARPETA_WEB / "static"), name="static")


@app.get("/", include_in_schema=False)
def pagina():
    return FileResponse(CARPETA_WEB / "index.html")


@app.get("/api/resumen", tags=["datos"])
def api_resumen():
    """Cifras clave de la pregunta principal."""
    return analisis.resumen()


@app.get("/api/analisis", tags=["datos"])
def api_analisis():
    """Tablas de las etapas 4 y 5 del notebook (gráficas y estadísticas)."""
    return analisis.analisis()


@app.get("/api/brujula", tags=["brujula"])
def api_brujula(
    nivel: str | None = Query(None, description="Pregrado, Maestría o Doctorado"),
    solo_tecnologia: bool = Query(False, description="Solo programas de tecnología"),
    presupuesto_max_usd: float | None = Query(None, ge=0, description="Costo máximo del primer año en USD"),
    max_resultados: int = Query(10, ge=1, le=100),
):
    """Brújula: filtra el catálogo por perfil y ordena por índice de accesibilidad."""
    if nivel not in (None, "", "Pregrado", "Maestría", "Doctorado"):
        nivel = None
    return {
        "filtros": {"nivel": nivel or None, "solo_tecnologia": solo_tecnologia,
                    "presupuesto_max_usd": presupuesto_max_usd},
        "resultados": analisis.brujula(nivel or None, solo_tecnologia, presupuesto_max_usd, max_resultados),
    }


@app.get("/api/convocatorias", tags=["datos"])
def api_convocatorias():
    """Convocatorias con financiamiento verificadas, ordenadas por fecha de cierre."""
    return analisis.convocatorias()
