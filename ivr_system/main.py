"""
Aplicación principal FastAPI
Punto de entrada del sistema IVR
"""

import logging
import sys
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import settings
from .api.routes import router
from .core.orchestrator import get_orchestrator, shutdown_orchestrator


# ============================================================================
# CONFIGURACIÓN DE LOGGING
# ============================================================================

def setup_logging():
    """Configurar logging de la aplicación"""
    log_format = (
        "[%(asctime)s] %(levelname)s [%(name)s:%(lineno)d] %(message)s"
    )
    
    logging.basicConfig(
        level=getattr(logging, settings.LOG_LEVEL),
        format=log_format,
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    # Reducir verbosidad de librerías
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("asyncio").setLevel(logging.WARNING)


setup_logging()
logger = logging.getLogger(__name__)


# ============================================================================
# EVENT HANDLERS
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Context manager para gestionar ciclo de vida de la aplicación
    
    Args:
        app: Instancia de FastAPI
    """
    # ===== STARTUP =====
    logger.info("=" * 80)
    logger.info(f"Iniciando {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info("=" * 80)
    
    logger.info(f"Entorno: {settings.ENVIRONMENT}")
    logger.info(f"Debug: {settings.DEBUG}")
    logger.info(f"STT Provider: {settings.STT_PROVIDER}")
    logger.info(f"TTS Provider: {settings.TTS_PROVIDER}")
    logger.info(f"AMI Enabled: {settings.AMI_ENABLED}")
    
    # Inicializar orquestador
    try:
        orchestrator = await get_orchestrator()
        logger.info("✓ Orquestador inicializado exitosamente")
    except Exception as e:
        logger.error(f"✗ Error inicializando orquestador: {str(e)}", exc_info=True)
        raise
    
    logger.info("=" * 80)
    logger.info(f"Sistema listo en http://{settings.API_HOST}:{settings.API_PORT}")
    logger.info(f"API docs disponible en http://{settings.API_HOST}:{settings.API_PORT}/docs")
    logger.info("=" * 80)
    
    yield
    
    # ===== SHUTDOWN =====
    logger.info("=" * 80)
    logger.info("Apagando sistema IVR...")
    logger.info("=" * 80)
    
    try:
        await shutdown_orchestrator()
        logger.info("✓ Orquestador desconectado exitosamente")
    except Exception as e:
        logger.error(f"✗ Error apagando: {str(e)}", exc_info=True)
    
    logger.info("Sistema detenido")


# ============================================================================
# CREAR APLICACIÓN
# ============================================================================

app = FastAPI(
    title=settings.APP_NAME,
    description="Sistema IVR Inteligente con IA - Telecomunicaciones y Hotel",
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)


# ============================================================================
# MIDDLEWARE
# ============================================================================

# CORS - Permitir acceso desde cualquier origen (configurar en producción)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.DEBUG else [settings.API_HOST],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# EXCEPTION HANDLERS
# ============================================================================

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Manejador global de excepciones"""
    logger.error(
        f"Excepción no manejada: {str(exc)}",
        exc_info=exc,
        extra={"path": request.url.path}
    )
    
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Error interno del servidor",
            "error_type": type(exc).__name__,
            "debug": str(exc) if settings.DEBUG else None
        }
    )


# ============================================================================
# RUTAS
# ============================================================================

# Incluir router de API
app.include_router(router)


# Ruta raíz
@app.get("/", tags=["Root"])
async def root():
    """Endpoint raíz"""
    return {
        "application": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "active",
        "documentation": "/docs",
        "api_prefix": settings.API_PREFIX
    }


# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    
    logger.info(f"Iniciando servidor Uvicorn...")
    
    uvicorn.run(
        "ivr_system.main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower(),
        access_log=True
    )
