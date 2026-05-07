"""
Rutas de API para el sistema IVR
Endpoints REST que exponen la funcionalidad del sistema
"""

import logging
from typing import Dict, Any
from datetime import datetime

from fastapi import APIRouter, HTTPException, Depends, Query
from fastapi.responses import JSONResponse

from ..models.schemas import (
    CallReceiveRequest, CallReceiveResponse, HealthCheckResponse,
    CallStatusEnum, CallSessionContext
)
from ..core.orchestrator import get_orchestrator


logger = logging.getLogger(__name__)

# Crear router de la API
router = APIRouter(prefix="/api/v1", tags=["IVR"])


# ============================================================================
# ENDPOINTS DE LLAMADAS
# ============================================================================

@router.post(
    "/call/receive",
    response_model=CallReceiveResponse,
    summary="Recibir nueva llamada",
    description="Registra una nueva llamada entrante en el sistema IVR"
)
async def receive_call(
    request: CallReceiveRequest,
    orchestrator = Depends(get_orchestrator)
) -> CallReceiveResponse:
    """
    Recibir y registrar una nueva llamada telefónica
    
    Args:
        request: Datos de la llamada (caller_id, etc.)
        orchestrator: Orquestador del sistema (inyectado)
        
    Returns:
        CallReceiveResponse con ID de llamada
        
    Raises:
        HTTPException: En caso de error
    """
    try:
        logger.info(f"Recibiendo llamada desde: {request.caller_id}")
        
        # Procesar llamada en el orquestador
        session = await orchestrator.receive_call(request)
        
        return CallReceiveResponse(
            call_id=session.call_id,
            status=session.status,
            message="Llamada registrada exitosamente"
        )
        
    except Exception as e:
        logger.error(f"Error recibiendo llamada: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=400,
            detail=f"Error procesando llamada: {str(e)}"
        )


@router.post(
    "/call/process-input",
    response_model=Dict[str, Any],
    summary="Procesar entrada de usuario",
    description="Procesa texto/audio del usuario y genera respuesta"
)
async def process_user_input(
    call_id: str = Query(..., description="ID de la llamada"),
    audio_file_path: str = Query(
        default="mock_input.wav",
        description="Ruta del archivo de audio a procesar"
    ),
    orchestrator = Depends(get_orchestrator)
) -> Dict[str, Any]:
    """
    Procesar entrada de usuario (simulada con archivo de audio).
    Ejecuta el pipeline completo: STT -> NLP -> Action -> TTS
    
    Args:
        call_id: ID de la llamada
        audio_file_path: Ruta del archivo de audio simulado
        orchestrator: Orquestador del sistema
        
    Returns:
        Dict con resultado de procesamiento
        
    Example:
        GET /api/v1/call/process-input?call_id=uuid&audio_file_path=/path/to/audio.wav
    """
    try:
        logger.info(
            f"Procesando entrada para llamada {call_id} "
            f"desde archivo {audio_file_path}"
        )
        
        result = await orchestrator.process_user_input(
            call_id, audio_file_path
        )
        
        return result
        
    except ValueError as e:
        logger.error(f"Llamada no encontrada: {call_id}")
        raise HTTPException(
            status_code=404,
            detail=f"Llamada no encontrada: {call_id}"
        )
    except Exception as e:
        logger.error(
            f"Error procesando entrada: {str(e)}", exc_info=True
        )
        raise HTTPException(
            status_code=400,
            detail=f"Error procesando entrada: {str(e)}"
        )


@router.post(
    "/call/end",
    response_model=Dict[str, Any],
    summary="Finalizar llamada",
    description="Termina una llamada activa"
)
async def end_call(
    call_id: str = Query(..., description="ID de la llamada"),
    orchestrator = Depends(get_orchestrator)
) -> Dict[str, Any]:
    """
    Finalizar una llamada
    
    Args:
        call_id: ID de la llamada
        orchestrator: Orquestador del sistema
        
    Returns:
        Dict con información de cierre
    """
    try:
        logger.info(f"Finalizando llamada: {call_id}")
        
        result = await orchestrator.end_call(call_id)
        
        if not result.get("success", True) and "error" in result:
            raise HTTPException(
                status_code=404,
                detail=result.get("error")
            )
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error finalizando llamada: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=400,
            detail=f"Error finalizando llamada: {str(e)}"
        )


@router.get(
    "/call/status/{call_id}",
    response_model=Dict[str, Any],
    summary="Obtener estado de llamada",
    description="Obtiene el estado actual de una llamada"
)
async def get_call_status(
    call_id: str,
    orchestrator = Depends(get_orchestrator)
) -> Dict[str, Any]:
    """
    Obtener estado de una llamada
    
    Args:
        call_id: ID de la llamada
        orchestrator: Orquestador del sistema
        
    Returns:
        Dict con estado de la llamada
        
    Raises:
        HTTPException 404: Si la llamada no existe
    """
    try:
        session = orchestrator.get_call_session(call_id)
        
        if not session:
            raise HTTPException(
                status_code=404,
                detail=f"Llamada no encontrada: {call_id}"
            )
        
        return {
            "call_id": call_id,
            "status": session.status.value,
            "caller_id": session.caller_id,
            "start_time": session.start_time.isoformat(),
            "end_time": session.end_time.isoformat()
            if session.end_time else None,
            "turn_count": session.context.turn_count,
            "room_number": session.context.room_number,
            "user_name": session.context.user_name,
            "intents_history": [
                {
                    "intent": i.intent.value,
                    "confidence": i.confidence
                }
                for i in session.intent_history
            ]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error obteniendo estado: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=400,
            detail=f"Error obteniendo estado: {str(e)}"
        )


# ============================================================================
# ENDPOINTS DE MONITOREO
# ============================================================================

@router.get(
    "/health",
    response_model=HealthCheckResponse,
    summary="Health Check",
    description="Verifica el estado del sistema"
)
async def health_check(
    orchestrator = Depends(get_orchestrator)
) -> HealthCheckResponse:
    """
    Verificar salud del sistema
    
    Returns:
        HealthCheckResponse con estado de servicios
    """
    try:
        from ..config import settings
        
        active_calls = orchestrator.get_active_calls()
        
        return HealthCheckResponse(
            status="healthy",
            timestamp=datetime.now(),
            services={
                "orchestrator": True,
                "stt_provider": True,
                "nlp_engine": True,
                "tts_provider": True,
                "ami_client": True
            },
            version=settings.APP_VERSION,
            active_calls=len(active_calls)
        )
        
    except Exception as e:
        logger.error(f"Error en health check: {str(e)}", exc_info=True)
        return HealthCheckResponse(
            status="degraded",
            timestamp=datetime.now(),
            services={
                "orchestrator": False
            },
            version=settings.APP_VERSION
        )


@router.get(
    "/calls/active",
    response_model=Dict[str, Any],
    summary="Llamadas activas",
    description="Obtiene lista de todas las llamadas activas"
)
async def get_active_calls(
    orchestrator = Depends(get_orchestrator)
) -> Dict[str, Any]:
    """
    Obtener todas las llamadas activas
    
    Returns:
        Dict con información de llamadas activas
    """
    try:
        active_calls = orchestrator.get_active_calls()
        
        return {
            "total": len(active_calls),
            "calls": [
                {
                    "call_id": call_id,
                    "caller_id": session.caller_id,
                    "status": session.status.value,
                    "turn_count": session.context.turn_count,
                    "duration_seconds": (
                        datetime.now() - session.start_time
                    ).total_seconds()
                }
                for call_id, session in active_calls.items()
            ]
        }
        
    except Exception as e:
        logger.error(f"Error obteniendo llamadas activas: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=400,
            detail=f"Error obteniendo llamadas activas: {str(e)}"
        )


# ============================================================================
# ENDPOINTS DE DIAGNÓSTICO
# ============================================================================

@router.post(
    "/diagnostic/test-stt",
    response_model=Dict[str, Any],
    summary="Test STT",
    description="Prueba el módulo de Speech-to-Text"
)
async def test_stt(
    audio_file_path: str = Query(
        default="mock_test.wav",
        description="Archivo de audio para prueba"
    ),
    orchestrator = Depends(get_orchestrator)
) -> Dict[str, Any]:
    """
    Prueba el módulo STT
    
    Args:
        audio_file_path: Ruta del archivo de audio
        orchestrator: Orquestador
        
    Returns:
        Dict con resultado de la prueba
    """
    try:
        from ..models.schemas import STTRequest
        from uuid import uuid4
        
        request = STTRequest(
            call_id=str(uuid4()),
            audio_file_path=audio_file_path
        )
        
        result = await orchestrator.stt_provider.transcribe(request)
        
        return {
            "success": True,
            "provider": type(orchestrator.stt_provider).__name__,
            "text": result.text,
            "confidence": result.confidence,
            "processing_time_ms": result.processing_time_ms
        }
        
    except Exception as e:
        logger.error(f"Error en test STT: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=400,
            detail=f"Error en test STT: {str(e)}"
        )


@router.post(
    "/diagnostic/test-nlp",
    response_model=Dict[str, Any],
    summary="Test NLP",
    description="Prueba el módulo de NLP"
)
async def test_nlp(
    text: str = Query(..., description="Texto a analizar"),
    orchestrator = Depends(get_orchestrator)
) -> Dict[str, Any]:
    """
    Prueba el módulo NLP
    
    Args:
        text: Texto a analizar
        orchestrator: Orquestador
        
    Returns:
        Dict con resultado del análisis
    """
    try:
        result = await orchestrator.nlp_engine.process_text(text)
        
        return {
            "success": True,
            "provider": type(orchestrator.nlp_engine).__name__,
            "intent": result.intent.value,
            "confidence": result.confidence,
            "entities": [
                {"type": e.type, "value": e.value}
                for e in result.entities
            ]
        }
        
    except Exception as e:
        logger.error(f"Error en test NLP: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=400,
            detail=f"Error en test NLP: {str(e)}"
        )


@router.post(
    "/diagnostic/test-tts",
    response_model=Dict[str, Any],
    summary="Test TTS",
    description="Prueba el módulo de Text-to-Speech"
)
async def test_tts(
    text: str = Query(..., description="Texto a convertir a voz"),
    orchestrator = Depends(get_orchestrator)
) -> Dict[str, Any]:
    """
    Prueba el módulo TTS
    
    Args:
        text: Texto a convertir
        orchestrator: Orquestador
        
    Returns:
        Dict con resultado de síntesis
    """
    try:
        from ..models.schemas import TTSRequest
        from uuid import uuid4
        
        request = TTSRequest(
            call_id=str(uuid4()),
            text=text
        )
        
        result = await orchestrator.tts_provider.synthesize(request)
        
        return {
            "success": True,
            "provider": type(orchestrator.tts_provider).__name__,
            "audio_url": result.audio_url,
            "duration_seconds": result.duration_seconds,
            "processing_time_ms": result.processing_time_ms
        }
        
    except Exception as e:
        logger.error(f"Error en test TTS: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=400,
            detail=f"Error en test TTS: {str(e)}"
        )
