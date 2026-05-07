"""
Módulo de Acciones
Ejecuta operaciones basadas en intenciones reconocidas
Integra con APIs externas (PMS, etc.)
"""

import logging
from typing import Dict, Any, Optional
from abc import ABC, abstractmethod
from datetime import datetime

from ...models.schemas import (
    ActionRequest, ActionResponse, IntentEnum, CallSessionContext
)


logger = logging.getLogger(__name__)


class ActionExecutor(ABC):
    """
    Clase abstracta para ejecutores de acciones
    Define interfaz para todas las acciones posibles
    """

    @abstractmethod
    async def execute(self, request: ActionRequest) -> ActionResponse:
        """
        Ejecutar la acción solicitada
        
        Args:
            request: ActionRequest con detalles
            
        Returns:
            ActionResponse con resultado
        """
        pass


class CheckInAction(ActionExecutor):
    """
    Ejecuta proceso de Check-In de huésped
    """

    async def execute(self, request: ActionRequest) -> ActionResponse:
        """
        Procesar check-in del huésped
        
        Args:
            request: ActionRequest con datos
            
        Returns:
            ActionResponse con confirmación
        """
        try:
            logger.info(f"Ejecutando CHECK-IN para llamada: {request.call_id}")
            
            # Extraer datos de entidades
            room_number = None
            guest_name = None
            
            if request.entities:
                room_number = request.entities.get("room_number")
                guest_name = request.entities.get("guest_name")
            
            # Simular validación con API PMS
            pms_response = await self._call_pms_api(
                "check-in",
                {
                    "room_number": room_number,
                    "guest_name": guest_name,
                    "timestamp": datetime.now().isoformat()
                }
            )
            
            if pms_response.get("success"):
                response_text = (
                    f"Bienvenido. Su check-in ha sido procesado. "
                    f"Su habitación está lista."
                )
                
                return ActionResponse(
                    success=True,
                    action_type="check_in",
                    response_text=response_text,
                    data={
                        "room_number": room_number,
                        "check_in_time": datetime.now().isoformat(),
                        "pms_reference": pms_response.get("reference_id")
                    }
                )
            else:
                return ActionResponse(
                    success=False,
                    action_type="check_in",
                    response_text="Disculpe, hay un problema con el check-in. Intente con recepción.",
                    error_message=pms_response.get("error")
                )
                
        except Exception as e:
            logger.error(f"Error en CHECK-IN: {str(e)}", exc_info=True)
            return ActionResponse(
                success=False,
                action_type="check_in",
                response_text="Error procesando su solicitud. Por favor intente más tarde.",
                error_message=str(e)
            )

    async def _call_pms_api(self, action: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Simular llamada a API del PMS (Property Management System)
        En producción, llamaría a la API real del hotel
        """
        # Simulación
        return {
            "success": True,
            "reference_id": f"CHK-IN-{datetime.now().timestamp()}",
            "message": "Check-in procesado exitosamente"
        }


class CheckOutAction(ActionExecutor):
    """
    Ejecuta proceso de Check-Out de huésped
    """

    async def execute(self, request: ActionRequest) -> ActionResponse:
        """
        Procesar check-out del huésped
        
        Args:
            request: ActionRequest con datos
            
        Returns:
            ActionResponse con confirmación
        """
        try:
            logger.info(f"Ejecutando CHECK-OUT para llamada: {request.call_id}")
            
            # Obtener contexto de la llamada
            guest_id = request.context.guest_id if request.context else None
            room_number = request.context.room_number if request.context else None
            
            # Simular validación con API PMS
            pms_response = await self._call_pms_api(
                "check-out",
                {
                    "guest_id": guest_id,
                    "room_number": room_number,
                    "timestamp": datetime.now().isoformat()
                }
            )
            
            if pms_response.get("success"):
                response_text = (
                    f"Su check-out ha sido procesado. "
                    f"Gracias por su estancia. Esperamos verle pronto."
                )
                
                return ActionResponse(
                    success=True,
                    action_type="check_out",
                    response_text=response_text,
                    data={
                        "checkout_time": datetime.now().isoformat(),
                        "total_amount": pms_response.get("total"),
                        "invoice_number": pms_response.get("invoice_id")
                    }
                )
            else:
                return ActionResponse(
                    success=False,
                    action_type="check_out",
                    response_text="Hay un problema procesando el check-out.",
                    error_message=pms_response.get("error")
                )
                
        except Exception as e:
            logger.error(f"Error en CHECK-OUT: {str(e)}", exc_info=True)
            return ActionResponse(
                success=False,
                action_type="check_out",
                response_text="Error procesando su solicitud.",
                error_message=str(e)
            )

    async def _call_pms_api(self, action: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Simular llamada a API del PMS"""
        return {
            "success": True,
            "total": 250.00,
            "invoice_id": f"INV-{datetime.now().timestamp()}",
            "message": "Check-out procesado exitosamente"
        }


class RoomServiceAction(ActionExecutor):
    """
    Gestiona solicitudes de servicio a la habitación
    """

    async def execute(self, request: ActionRequest) -> ActionResponse:
        """
        Procesar solicitud de servicio a habitación
        
        Args:
            request: ActionRequest
            
        Returns:
            ActionResponse
        """
        try:
            logger.info(f"Ejecutando ROOM SERVICE para llamada: {request.call_id}")
            
            service_type = request.entities.get("service_type", "general")
            room_number = request.context.room_number if request.context else None
            
            # Simular creación de orden de servicio
            service_response = await self._create_service_order(
                room_number,
                service_type,
                request.call_id
            )
            
            if service_response.get("success"):
                response_text = (
                    f"Su solicitud de {service_type} ha sido registrada. "
                    f"Le atenderemos en breve. "
                    f"Número de orden: {service_response.get('order_id')}"
                )
                
                return ActionResponse(
                    success=True,
                    action_type="room_service",
                    response_text=response_text,
                    data={
                        "order_id": service_response.get("order_id"),
                        "estimated_time": service_response.get("eta"),
                        "service_type": service_type
                    }
                )
            else:
                response_text = "Disculpe, no podemos procesar su solicitud en este momento."
                return ActionResponse(
                    success=False,
                    action_type="room_service",
                    response_text=response_text,
                    error_message=service_response.get("error")
                )
                
        except Exception as e:
            logger.error(f"Error en ROOM SERVICE: {str(e)}", exc_info=True)
            return ActionResponse(
                success=False,
                action_type="room_service",
                response_text="Error procesando su solicitud.",
                error_message=str(e)
            )

    async def _create_service_order(
        self, room: Optional[str], service_type: str, call_id: str
    ) -> Dict[str, Any]:
        """Simular creación de orden de servicio"""
        return {
            "success": True,
            "order_id": f"SVC-{call_id[-8:]}",
            "eta": "10 minutos",
            "message": "Orden creada exitosamente"
        }


class ReceptionAction(ActionExecutor):
    """
    Conecta con recepción o proporciona información
    """

    async def execute(self, request: ActionRequest) -> ActionResponse:
        """
        Procesar solicitud de recepción
        
        Args:
            request: ActionRequest
            
        Returns:
            ActionResponse
        """
        try:
            logger.info(f"Conectando RECEPCIÓN para llamada: {request.call_id}")
            
            response_text = (
                "Un momento, le estoy transfiriendo con recepción. "
                "Gracias por su paciencia."
            )
            
            return ActionResponse(
                success=True,
                action_type="reception",
                response_text=response_text,
                data={
                    "action": "transfer_to_reception",
                    "timestamp": datetime.now().isoformat()
                }
            )
            
        except Exception as e:
            logger.error(f"Error en RECEPCIÓN: {str(e)}", exc_info=True)
            return ActionResponse(
                success=False,
                action_type="reception",
                response_text="Error procesando su solicitud.",
                error_message=str(e)
            )


class ComplaintAction(ActionExecutor):
    """
    Registra quejas y genera órdenes de mantenimiento
    """

    async def execute(self, request: ActionRequest) -> ActionResponse:
        """
        Registrar queja del huésped
        
        Args:
            request: ActionRequest
            
        Returns:
            ActionResponse
        """
        try:
            logger.info(f"Registrando QUEJA para llamada: {request.call_id}")
            
            complaint_type = request.entities.get("complaint_type", "general")
            room_number = request.context.room_number if request.context else None
            
            # Registrar queja
            complaint_response = await self._register_complaint(
                room_number,
                complaint_type,
                request.call_id
            )
            
            response_text = (
                f"Hemos registrado su queja. "
                f"Número de referencia: {complaint_response.get('ticket_id')}. "
                f"Será atendido a la brevedad."
            )
            
            return ActionResponse(
                success=True,
                action_type="complaint",
                response_text=response_text,
                data={
                    "ticket_id": complaint_response.get("ticket_id"),
                    "complaint_type": complaint_type
                }
            )
            
        except Exception as e:
            logger.error(f"Error registrando QUEJA: {str(e)}", exc_info=True)
            return ActionResponse(
                success=False,
                action_type="complaint",
                response_text="Error registrando su queja.",
                error_message=str(e)
            )

    async def _register_complaint(
        self, room: Optional[str], complaint_type: str, call_id: str
    ) -> Dict[str, Any]:
        """Simular registro de queja"""
        return {
            "success": True,
            "ticket_id": f"COMP-{call_id[-8:]}",
            "message": "Queja registrada"
        }


class InquiryAction(ActionExecutor):
    """
    Responde consultas frecuentes
    """

    # Base de conocimiento simple
    FAQ_DATABASE = {
        "restaurant": "Nuestro restaurante está abierto de 6:30 a 23:00 horas.",
        "wifi": "La contraseña WiFi está en la bienvenida. Red: HotelXYZ-Guest",
        "checkout_time": "El checkout es a las 11:00 am. Late checkout disponible por $25.",
        "breakfast": "El desayuno se sirve de 6:30 a 10:00 am en el comedor principal.",
        "swimming_pool": "La piscina está abierta de 8:00 am a 20:00 horas.",
        "gym": "El gimnasio está abierto 24/7 con tarjeta de habitación."
    }

    async def execute(self, request: ActionRequest) -> ActionResponse:
        """
        Responder consulta del huésped
        
        Args:
            request: ActionRequest
            
        Returns:
            ActionResponse
        """
        try:
            logger.info(f"Procesando CONSULTA para llamada: {request.call_id}")
            
            # Buscar tema de consulta
            inquiry_topic = request.entities.get("topic", "general")
            
            response_text = self.FAQ_DATABASE.get(
                inquiry_topic.lower(),
                "Esa información está disponible en recepción."
            )
            
            return ActionResponse(
                success=True,
                action_type="inquiry",
                response_text=response_text,
                data={"topic": inquiry_topic}
            )
            
        except Exception as e:
            logger.error(f"Error procesando CONSULTA: {str(e)}", exc_info=True)
            return ActionResponse(
                success=False,
                action_type="inquiry",
                response_text="No pude procesar su consulta.",
                error_message=str(e)
            )


class UnknownAction(ActionExecutor):
    """
    Maneja intenciones desconocidas
    """

    async def execute(self, request: ActionRequest) -> ActionResponse:
        """
        Procesar intención desconocida
        
        Args:
            request: ActionRequest
            
        Returns:
            ActionResponse
        """
        logger.warning(f"Intención desconocida en llamada: {request.call_id}")
        
        return ActionResponse(
            success=False,
            action_type="unknown",
            response_text=(
                "Disculpe, no entendí bien su solicitud. "
                "Por favor, conectemos con recepción para mejor asistencia."
            ),
            data={}
        )


def get_action_executor(intent: IntentEnum) -> ActionExecutor:
    """
    Factory function para obtener el ejecutor de acción correspondiente
    
    Args:
        intent: Intención a ejecutar
        
    Returns:
        Instancia del ActionExecutor
    """
    executors_map = {
        IntentEnum.CHECK_IN: CheckInAction,
        IntentEnum.CHECK_OUT: CheckOutAction,
        IntentEnum.ROOM_SERVICE: RoomServiceAction,
        IntentEnum.RECEPTION: ReceptionAction,
        IntentEnum.COMPLAINT: ComplaintAction,
        IntentEnum.INQUIRY: InquiryAction,
        IntentEnum.BOOKING: InquiryAction,  # Usar InquiryAction como fallback
        IntentEnum.UNKNOWN: UnknownAction
    }
    
    executor_class = executors_map.get(intent, UnknownAction)
    logger.info(f"Obtiendo action executor para intención: {intent}")
    
    return executor_class()
