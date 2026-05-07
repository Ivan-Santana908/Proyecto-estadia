"""
Modelos de datos para el sistema IVR.
Utiliza Pydantic para validación de esquemas.
"""

from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field, ConfigDict


# ============================================================================
# ENUMS
# ============================================================================

class CallStatusEnum(str, Enum):
    """Estados posibles de una llamada"""
    INCOMING = "incoming"
    ACTIVE = "active"
    PROCESSING = "processing"
    WAITING_INPUT = "waiting_input"
    CLOSED = "closed"
    ERROR = "error"
    TIMEOUT = "timeout"


class IntentEnum(str, Enum):
    """Intenciones reconocidas del usuario (multi-industria)"""
    # --- Hotel ---
    CHECK_IN = "check_in"
    CHECK_OUT = "check_out"
    ROOM_SERVICE = "room_service"
    RECEPTION = "reception"
    COMPLAINT = "complaint"
    INQUIRY = "inquiry"
    BOOKING = "booking"
    # --- Genéricas (multi-industria) ---
    PRODUCT_SEARCH = "product_search"         # Buscar producto/medicamento
    AVAILABILITY_CHECK = "availability_check"  # Consultar disponibilidad/stock
    PRICE_INQUIRY = "price_inquiry"           # Consultar precio
    STORE_LOCATION = "store_location"         # Ubicar sucursal/tienda
    APPOINTMENT = "appointment"               # Agendar cita
    TRANSFER_AGENT = "transfer_agent"         # Transferir a humano
    GREETING = "greeting"                     # Saludo
    FAREWELL = "farewell"                     # Despedida
    GENERAL_INQUIRY = "general_inquiry"       # Consulta general
    UNKNOWN = "unknown"


# ============================================================================
# MODELOS DE REQUEST/RESPONSE
# ============================================================================

class STTRequest(BaseModel):
    """
    Request para procesamiento de Speech-to-Text
    """
    call_id: str = Field(..., description="ID único de la llamada")
    audio_file_path: str = Field(..., description="Ruta del archivo de audio")
    audio_format: str = Field(default="wav", description="Formato del audio")
    language: Optional[str] = Field(default="es", description="Código de idioma")

    model_config = ConfigDict(json_schema_extra={
        "example": {
            "call_id": "call_12345",
            "audio_file_path": "/tmp/call_12345.wav",
            "audio_format": "wav",
            "language": "es"
        }
    })


class STTResponse(BaseModel):
    """
    Response del procesamiento Speech-to-Text
    """
    call_id: str = Field(..., description="ID de la llamada")
    text: str = Field(..., description="Texto reconocido")
    confidence: float = Field(..., description="Confianza del reconocimiento (0-1)")
    language: str = Field(..., description="Idioma detectado")
    processing_time_ms: float = Field(..., description="Tiempo de procesamiento")

    model_config = ConfigDict(json_schema_extra={
        "example": {
            "call_id": "call_12345",
            "text": "Quiero hacer check-in en la habitación 304",
            "confidence": 0.95,
            "language": "es",
            "processing_time_ms": 2500
        }
    })


class Entity(BaseModel):
    """Entidad extraída del texto"""
    type: str = Field(..., description="Tipo de entidad")
    value: str = Field(..., description="Valor de la entidad")
    confidence: float = Field(default=1.0, description="Confianza de la extracción")


class IntentResult(BaseModel):
    """
    Resultado del análisis de intención NLP
    """
    intent: IntentEnum = Field(..., description="Intención identificada")
    confidence: float = Field(..., description="Confianza del reconocimiento")
    entities: List[Entity] = Field(default_factory=list, description="Entidades extraídas")
    raw_text: str = Field(..., description="Texto original")
    language: str = Field(..., description="Idioma del texto")
    suggested_response: Optional[str] = Field(
        default=None,
        description="Respuesta sugerida por la IA para decir al usuario"
    )

    model_config = ConfigDict(json_schema_extra={
        "example": {
            "intent": "check_in",
            "confidence": 0.92,
            "entities": [
                {"type": "room_number", "value": "304", "confidence": 1.0},
                {"type": "person_name", "value": "Juan", "confidence": 0.85}
            ],
            "raw_text": "Quiero hacer check-in en la habitación 304",
            "language": "es"
        }
    })


class TTSRequest(BaseModel):
    """
    Request para procesamiento de Text-to-Speech
    """
    call_id: str = Field(..., description="ID de la llamada")
    text: str = Field(..., description="Texto a convertir a voz")
    language: str = Field(default="es-ES", description="Idioma de salida")
    voice: Optional[str] = Field(default=None, description="Voz específica")

    model_config = ConfigDict(json_schema_extra={
        "example": {
            "call_id": "call_12345",
            "text": "Bienvenido al hotel. Su habitación está lista.",
            "language": "es-ES"
        }
    })


class TTSResponse(BaseModel):
    """
    Response del procesamiento Text-to-Speech
    """
    call_id: str = Field(..., description="ID de la llamada")
    audio_url: str = Field(..., description="URL o ruta del audio generado")
    audio_format: str = Field(default="mp3", description="Formato del audio")
    duration_seconds: float = Field(..., description="Duración del audio")
    processing_time_ms: float = Field(..., description="Tiempo de procesamiento")


class CallSessionContext(BaseModel):
    """
    Contexto persistente de una sesión de llamada
    """
    user_name: Optional[str] = Field(default=None, description="Nombre del usuario")
    guest_id: Optional[str] = Field(default=None, description="ID del huésped")
    reservation_id: Optional[str] = Field(default=None, description="ID de reserva")
    room_number: Optional[str] = Field(default=None, description="Número de habitación")
    turn_count: int = Field(default=0, description="Número de turnos en la conversación")
    last_intent: Optional[IntentEnum] = Field(default=None, description="Última intención")
    custom_data: Dict[str, Any] = Field(default_factory=dict, description="Datos personalizados")


class CallSession(BaseModel):
    """
    Modelo completo de una sesión de llamada telefónica
    """
    call_id: str = Field(..., description="ID único de la llamada (UUID)")
    caller_id: str = Field(..., description="Número telefónico del llamante")
    status: CallStatusEnum = Field(..., description="Estado actual de la llamada")
    start_time: datetime = Field(..., description="Hora de inicio")
    end_time: Optional[datetime] = Field(default=None, description="Hora de finalización")
    context: CallSessionContext = Field(default_factory=CallSessionContext, description="Contexto de la sesión")
    intent_history: List[IntentResult] = Field(default_factory=list, description="Historial de intenciones")
    
    model_config = ConfigDict(json_schema_extra={
        "example": {
            "call_id": "550e8400-e29b-41d4-a716-446655440000",
            "caller_id": "+34612345678",
            "status": "active",
            "start_time": "2024-01-15T10:30:00Z",
            "context": {
                "guest_id": "GUEST123",
                "room_number": "304",
                "turn_count": 2
            }
        }
    })


class ActionRequest(BaseModel):
    """
    Request para ejecutar una acción basada en la intención
    """
    call_id: str = Field(..., description="ID de la llamada")
    intent: IntentEnum = Field(..., description="Intención a ejecutar")
    entities: Dict[str, Any] = Field(default_factory=dict, description="Entidades para la acción")
    context: Optional[CallSessionContext] = Field(default=None, description="Contexto de la sesión")


class ActionResponse(BaseModel):
    """
    Response de la ejecución de una acción
    """
    success: bool = Field(..., description="Éxito de la acción")
    action_type: str = Field(..., description="Tipo de acción ejecutada")
    response_text: str = Field(..., description="Texto de respuesta al usuario")
    data: Dict[str, Any] = Field(default_factory=dict, description="Datos resultantes")
    error_message: Optional[str] = Field(default=None, description="Mensaje de error si aplicable")


class CallReceiveRequest(BaseModel):
    """
    Request para recibir una nueva llamada
    """
    caller_id: str = Field(..., description="Número telefónico del llamante")
    call_channel: Optional[str] = Field(default=None, description="Canal de llamada Asterisk")
    unique_id: Optional[str] = Field(default=None, description="ID único de Asterisk")


class CallReceiveResponse(BaseModel):
    """
    Response para confirmación de recepción de llamada
    """
    call_id: str = Field(..., description="ID generado para la llamada")
    status: CallStatusEnum = Field(..., description="Estado inicial")
    message: str = Field(..., description="Mensaje de confirmación")


class HealthCheckResponse(BaseModel):
    """
    Response del health check
    """
    status: str = Field(..., description="Estado del sistema")
    timestamp: datetime = Field(..., description="Timestamp de la verificación")
    services: Dict[str, bool] = Field(default_factory=dict, description="Estado de servicios")
    version: str = Field(..., description="Versión de la aplicación")
