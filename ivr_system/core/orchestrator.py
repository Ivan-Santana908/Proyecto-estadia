"""
Orquestador central del sistema IVR
Coordina el flujo de procesamiento de llamadas
"""

import logging
import uuid
from typing import Dict, Optional
from datetime import datetime
from enum import Enum

from ..models.schemas import (
    CallSession, CallSessionContext, CallStatusEnum, IntentEnum, CallReceiveRequest
)
from ..modules.speech_to_text import get_stt_provider
from ..modules.nlp import get_nlp_engine
from ..modules.actions import get_action_executor
from ..modules.text_to_speech import get_tts_provider
from ..modules.telephony import get_ami_client, CallManager
from ..plugins import get_plugin
from ..config import settings


logger = logging.getLogger(__name__)


class CallOrchestrator:
    """
    Orquestador principal del sistema IVR.
    Coordina STT, NLP, Actions y TTS.
    Mantiene estado de llamadas.
    """

    def __init__(self):
        """Inicializar el orquestador"""
        self.logger = logging.getLogger(__name__)
        
        # Proveedores y motores
        self.stt_provider = get_stt_provider(settings.STT_PROVIDER)
        self.nlp_engine = get_nlp_engine(settings.NLP_ENGINE)
        self.tts_provider = get_tts_provider(settings.TTS_PROVIDER)
        
        # Cliente AMI y gestor de llamadas
        self.ami_client = get_ami_client(
            enabled=settings.AMI_ENABLED,
            host=settings.AMI_HOST,
            port=settings.AMI_PORT,
            user=settings.AMI_USER,
            password=settings.AMI_PASSWORD
        )
        self.call_manager = CallManager(self.ami_client)
        
        # Plugin de industria
        self.plugin = get_plugin(settings.INDUSTRY_TYPE, settings.BUSINESS_NAME)
        
        # Almacenamiento de sesiones en memoria
        # En producción, usar Redis o base de datos
        self.active_sessions: Dict[str, CallSession] = {}
        
        self.logger.info(
            "CallOrchestrator inicializado (plugin: %s)", self.plugin.name
        )

    async def initialize(self) -> bool:
        """
        Inicializar el orquestador (conectar a AMI)
        
        Returns:
            bool: Éxito
        """
        try:
            success = await self.call_manager.initialize()
            if success:
                self.logger.info("CallOrchestrator conectado y listo")
            return success
        except Exception as e:
            self.logger.error(f"Error inicializando: {str(e)}", exc_info=True)
            return False

    async def shutdown(self) -> bool:
        """
        Cerrar el orquestador (desconectar de AMI)
        
        Returns:
            bool: Éxito
        """
        try:
            await self.call_manager.disconnect()
            self.logger.info("CallOrchestrator desconectado")
            return True
        except Exception as e:
            self.logger.error(f"Error cerrando: {str(e)}", exc_info=True)
            return False

    async def receive_call(self, request: CallReceiveRequest) -> CallSession:
        """
        Procesar una nueva llamada entrante
        
        Args:
            request: Datos de la llamada
            
        Returns:
            CallSession con la sesión creada
        """
        try:
            # Generar ID único de llamada
            call_id = str(uuid.uuid4())
            
            self.logger.info(
                f"Nueva llamada recibida: {call_id} "
                f"desde {request.caller_id}"
            )
            
            # Crear sesión de llamada
            session = CallSession(
                call_id=call_id,
                caller_id=request.caller_id,
                status=CallStatusEnum.INCOMING,
                start_time=datetime.now(),
                context=CallSessionContext()
            )
            
            # Almacenar sesión
            self.active_sessions[call_id] = session
            
            # Cambiar estado a activa
            session.status = CallStatusEnum.ACTIVE
            
            return session
            
        except Exception as e:
            self.logger.error(f"Error recibiendo llamada: {str(e)}", exc_info=True)
            raise

    async def process_user_input(
        self, call_id: str, audio_file_path: str
    ) -> Dict:
        """
        Procesar entrada de usuario (audio o texto simulado).
        Ejecuta el pipeline completo: STT -> NLP -> Action -> TTS
        
        Args:
            call_id: ID de la llamada
            audio_file_path: Ruta del archivo de audio
            
        Returns:
            Dict con resultado de procesamiento
        """
        try:
            session = self.active_sessions.get(call_id)
            if not session:
                raise ValueError(f"Sesión no encontrada: {call_id}")
            
            # Actualizar estado
            session.status = CallStatusEnum.PROCESSING
            
            self.logger.info(f"Procesando entrada para llamada: {call_id}")
            
            # ========== PASO 1: SPEECH-TO-TEXT ==========
            self.logger.info("→ Ejecutando Speech-to-Text...")
            from ..models.schemas import STTRequest
            stt_request = STTRequest(
                call_id=call_id,
                audio_file_path=audio_file_path,
                language=settings.STT_LANGUAGE
            )
            stt_response = await self.stt_provider.transcribe(stt_request)
            user_text = stt_response.text
            
            self.logger.info(f"  ✓ STT completado: '{user_text[:50]}...'")
            
            # ========== PASO 2: NLP (Intent Recognition) ==========
            self.logger.info("→ Ejecutando NLP...")
            intent_result = await self.nlp_engine.process_text(
                user_text,
                language=stt_response.language
            )
            
            # Agregar al historial
            session.intent_history.append(intent_result)
            session.context.last_intent = intent_result.intent
            session.context.turn_count += 1
            
            # Extraer entidades y agregar al contexto
            for entity in intent_result.entities:
                if entity.type == "room_number":
                    session.context.room_number = entity.value
                elif entity.type == "person_name":
                    session.context.user_name = entity.value
            
            self.logger.info(
                f"  ✓ NLP completado: Intención={intent_result.intent}, "
                f"Confianza={intent_result.confidence:.2f}"
            )
            
            # ========== PASO 3: ACTION EXECUTION ==========
            # Si la IA sugirió una respuesta directa, usarla;
            # si no, usar el plugin de industria para generar la respuesta
            if intent_result.suggested_response:
                self.logger.info("→ Usando respuesta sugerida por IA...")
                response_text = intent_result.suggested_response
                from ..models.schemas import ActionResponse
                action_response = ActionResponse(
                    action_type=intent_result.intent.value,
                    success=True,
                    response_text=response_text,
                    data={
                        "source": "ai",
                        "entities": {e.type: e.value for e in intent_result.entities},
                    },
                )
            else:
                self.logger.info(
                    "→ Ejecutando acción via plugin: %s", self.plugin.name
                )
                entities_dict = {e.type: e.value for e in intent_result.entities}
                action_response = await self.plugin.handle_action(
                    intent_result.intent,
                    entities_dict,
                    context={"session": session.context} if session.context else None,
                )
                response_text = action_response.response_text
            
            self.logger.info(
                f"  ✓ Acción completada: {action_response.action_type} "
                f"(Éxito: {action_response.success})"
            )
            
            # ========== PASO 4: TEXT-TO-SPEECH ==========
            self.logger.info("→ Ejecutando Text-to-Speech...")
            from ..models.schemas import TTSRequest
            tts_request = TTSRequest(
                call_id=call_id,
                text=response_text,
                language=settings.TTS_LANGUAGE
            )
            tts_response = await self.tts_provider.synthesize(tts_request)
            
            self.logger.info(
                f"  ✓ TTS completado: {tts_response.duration_seconds:.2f}s audio"
            )
            
            # ========== VERIFICAR CONTINUIDAD DE LLAMADA ==========
            if session.context.turn_count >= settings.CALL_MAX_TURNS:
                session.status = CallStatusEnum.CLOSED
                self.logger.info(
                    f"Llamada alcanzó máximo de turnos: {session.context.turn_count}"
                )
            else:
                session.status = CallStatusEnum.WAITING_INPUT
            
            # Construir respuesta completa
            result = {
                "call_id": call_id,
                "success": True,
                "stt": {
                    "text": user_text,
                    "confidence": stt_response.confidence,
                    "processing_time_ms": stt_response.processing_time_ms
                },
                "nlp": {
                    "intent": intent_result.intent.value,
                    "confidence": intent_result.confidence,
                    "entities": [
                        {"type": e.type, "value": e.value}
                        for e in intent_result.entities
                    ]
                },
                "action": {
                    "action_type": action_response.action_type,
                    "success": action_response.success,
                    "response_text": action_response.response_text,
                    "data": action_response.data
                },
                "tts": {
                    "audio_url": tts_response.audio_url,
                    "duration_seconds": tts_response.duration_seconds,
                    "processing_time_ms": tts_response.processing_time_ms
                },
                "call_status": session.status.value,
                "turn_count": session.context.turn_count
            }
            
            return result
            
        except Exception as e:
            self.logger.error(
                f"Error procesando entrada: {str(e)}", exc_info=True
            )
            
            # Actualizar estado de sesión si existe
            if call_id in self.active_sessions:
                self.active_sessions[call_id].status = CallStatusEnum.ERROR
            
            return {
                "call_id": call_id,
                "success": False,
                "error": str(e),
                "call_status": CallStatusEnum.ERROR.value
            }

    async def end_call(self, call_id: str) -> Dict:
        """
        Finalizar una llamada
        
        Args:
            call_id: ID de la llamada
            
        Returns:
            Dict con información de cierre
        """
        try:
            session = self.active_sessions.get(call_id)
            if not session:
                raise ValueError(f"Sesión no encontrada: {call_id}")
            
            self.logger.info(f"Finalizando llamada: {call_id}")
            
            session.status = CallStatusEnum.CLOSED
            session.end_time = datetime.now()
            
            # Calcular duración
            duration = (session.end_time - session.start_time).total_seconds()
            
            result = {
                "call_id": call_id,
                "status": "closed",
                "duration_seconds": duration,
                "turn_count": session.context.turn_count,
                "intents_detected": len(session.intent_history),
                "last_intent": session.intent_history[-1].intent.value
                if session.intent_history else None
            }
            
            # Mantener sesión en historial por un tiempo (para auditoría)
            # En producción, guardaría en base de datos
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error finalizando llamada: {str(e)}", exc_info=True)
            return {
                "call_id": call_id,
                "success": False,
                "error": str(e)
            }

    def get_call_session(self, call_id: str) -> Optional[CallSession]:
        """
        Obtener estado de una sesión de llamada
        
        Args:
            call_id: ID de la llamada
            
        Returns:
            CallSession o None si no existe
        """
        return self.active_sessions.get(call_id)

    def get_active_calls(self) -> Dict[str, CallSession]:
        """
        Obtener todas las llamadas activas
        
        Returns:
            Dict de sesiones activas
        """
        return {
            cid: session
            for cid, session in self.active_sessions.items()
            if session.status in [
                CallStatusEnum.ACTIVE,
                CallStatusEnum.PROCESSING,
                CallStatusEnum.WAITING_INPUT
            ]
        }


# Instancia global del orquestador
_orchestrator: Optional[CallOrchestrator] = None


async def get_orchestrator() -> CallOrchestrator:
    """
    Obtener instancia global del orquestador
    
    Returns:
        CallOrchestrator inicializado
    """
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = CallOrchestrator()
        await _orchestrator.initialize()
    return _orchestrator


async def shutdown_orchestrator() -> None:
    """Apagar el orquestador"""
    global _orchestrator
    if _orchestrator:
        await _orchestrator.shutdown()
        _orchestrator = None
