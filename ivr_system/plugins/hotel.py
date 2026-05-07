"""
Plugin de Industria: Hotel.

Maneja intenciones específicas de un hotel:
check-in, check-out, room service, quejas, consultas, reservaciones.
Incluye datos de ejemplo para demos.
"""

import logging
from typing import Dict, Any, Optional

from . import IndustryPlugin
from ..models.schemas import IntentEnum, ActionResponse


logger = logging.getLogger(__name__)


# Base de datos simulada del hotel
HOTEL_DATA = {
    "rooms": {
        "101": {"type": "sencilla", "status": "disponible", "price": 800, "floor": 1},
        "102": {"type": "sencilla", "status": "ocupada", "guest": "Juan Pérez", "floor": 1},
        "201": {"type": "doble", "status": "disponible", "price": 1200, "floor": 2},
        "202": {"type": "doble", "status": "ocupada", "guest": "María López", "floor": 2},
        "301": {"type": "suite", "status": "disponible", "price": 2500, "floor": 3},
        "304": {"type": "suite", "status": "ocupada", "guest": "Carlos García", "floor": 3},
    },
    "services": {
        "restaurante": {"horario": "7:00 AM - 10:00 PM", "ubicacion": "Planta baja"},
        "alberca": {"horario": "8:00 AM - 9:00 PM", "ubicacion": "Azotea"},
        "gym": {"horario": "6:00 AM - 10:00 PM", "ubicacion": "Piso 2"},
        "spa": {"horario": "9:00 AM - 7:00 PM", "ubicacion": "Piso 2"},
        "bar": {"horario": "5:00 PM - 12:00 AM", "ubicacion": "Lobby"},
    },
    "room_service_menu": {
        "pizza": {"price": 180, "time": "25-30 min"},
        "hamburguesa": {"price": 150, "time": "20-25 min"},
        "ensalada": {"price": 120, "time": "15-20 min"},
        "club sandwich": {"price": 140, "time": "15-20 min"},
        "sopa": {"price": 90, "time": "15 min"},
        "café": {"price": 45, "time": "10 min"},
        "agua": {"price": 30, "time": "5 min"},
        "cerveza": {"price": 60, "time": "5 min"},
        "vino": {"price": 150, "time": "5 min"},
    },
}


class HotelPlugin(IndustryPlugin):
    """Plugin para hoteles con funcionalidades de hospitalidad."""

    def __init__(self, business_name: str = "Hotel Demo"):
        self.business_name = business_name
        self.data = HOTEL_DATA
        self.logger = logging.getLogger(__name__)

    @property
    def name(self) -> str:
        return f"Hotel - {self.business_name}"

    @property
    def industry_type(self) -> str:
        return "hotel"

    def get_welcome_message(self) -> str:
        return (
            f"Gracias por llamar a {self.business_name}. "
            "¿En qué puedo ayudarle? Puedo asistirle con check-in, "
            "check-out, servicio a la habitación, información de servicios "
            "o cualquier otra consulta."
        )

    def get_system_prompt(self, business_name: str) -> str:
        # El system prompt ya está definido en ai_engine.py por industria
        # Este método permite override si se necesita
        return ""

    async def handle_action(
        self,
        intent: IntentEnum,
        entities: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> ActionResponse:
        """Ejecutar acción específica de hotel."""

        handlers = {
            IntentEnum.CHECK_IN: self._handle_check_in,
            IntentEnum.CHECK_OUT: self._handle_check_out,
            IntentEnum.ROOM_SERVICE: self._handle_room_service,
            IntentEnum.INQUIRY: self._handle_inquiry,
            IntentEnum.COMPLAINT: self._handle_complaint,
            IntentEnum.BOOKING: self._handle_booking,
            IntentEnum.RECEPTION: self._handle_transfer,
            IntentEnum.TRANSFER_AGENT: self._handle_transfer,
            IntentEnum.GREETING: self._handle_greeting,
            IntentEnum.FAREWELL: self._handle_farewell,
        }

        handler = handlers.get(intent, self._handle_default)
        return await handler(entities, context)

    # =========================================================================
    # HANDLERS POR INTENCIÓN
    # =========================================================================

    async def _handle_check_in(
        self, entities: Dict[str, Any], context: Optional[Dict] = None
    ) -> ActionResponse:
        room = entities.get("room_number", "")
        guest = entities.get("person_name", "Huésped")

        if room and room in self.data["rooms"]:
            room_info = self.data["rooms"][room]
            if room_info["status"] == "disponible":
                response = (
                    f"Perfecto, {guest}. La habitación {room} es una "
                    f"{room_info['type']} en el piso {room_info['floor']}. "
                    f"Su tarifa es de ${room_info['price']} por noche. "
                    "Procedo a registrarlo. ¡Bienvenido!"
                )
            else:
                response = (
                    f"Lo siento, la habitación {room} está ocupada actualmente. "
                    "Le puedo ofrecer otra habitación disponible. "
                    "¿Desea que le sugiera opciones?"
                )
        else:
            available = [
                f"{num} ({info['type']}, ${info['price']}/noche)"
                for num, info in self.data["rooms"].items()
                if info["status"] == "disponible"
            ]
            response = (
                f"Bienvenido a {self.business_name}. "
                f"Tenemos las siguientes habitaciones disponibles: "
                f"{', '.join(available)}. ¿Cuál prefiere?"
            )

        return ActionResponse(
            action_type="check_in",
            success=True,
            response_text=response,
            data={"room": room, "guest": guest},
        )

    async def _handle_check_out(
        self, entities: Dict[str, Any], context: Optional[Dict] = None
    ) -> ActionResponse:
        room = entities.get("room_number", "")

        if room and room in self.data["rooms"]:
            room_info = self.data["rooms"][room]
            if room_info["status"] == "ocupada":
                guest = room_info.get("guest", "Huésped")
                response = (
                    f"Entendido, {guest}. Procedo con su check-out de la "
                    f"habitación {room}. Su cuenta total será enviada a "
                    "recepción. ¡Gracias por su estancia y esperamos verle pronto!"
                )
            else:
                response = f"La habitación {room} no tiene registro de ocupación activo."
        else:
            response = (
                "Para proceder con el check-out, necesito su número de habitación. "
                "¿Podría proporcionármelo?"
            )

        return ActionResponse(
            action_type="check_out",
            success=True,
            response_text=response,
            data={"room": room},
        )

    async def _handle_room_service(
        self, entities: Dict[str, Any], context: Optional[Dict] = None
    ) -> ActionResponse:
        service_type = entities.get("service_type", "").lower()
        room = entities.get("room_number", "")

        # Buscar en el menú
        menu_item = None
        for item_name, item_info in self.data["room_service_menu"].items():
            if item_name in service_type or service_type in item_name:
                menu_item = (item_name, item_info)
                break

        if menu_item:
            name, info = menu_item
            response = (
                f"Excelente elección. {name.title()} tiene un costo de "
                f"${info['price']} y el tiempo estimado de entrega es de "
                f"{info['time']}. ¿Confirmo el pedido"
            )
            if room:
                response += f" para la habitación {room}?"
            else:
                response += "? ¿A qué habitación lo envío?"
        else:
            menu_items = ", ".join(
                f"{n} (${i['price']})" for n, i in self.data["room_service_menu"].items()
            )
            response = (
                "Nuestro menú de servicio a la habitación incluye: "
                f"{menu_items}. ¿Qué le gustaría ordenar?"
            )

        return ActionResponse(
            action_type="room_service",
            success=True,
            response_text=response,
            data={"item": service_type, "room": room},
        )

    async def _handle_inquiry(
        self, entities: Dict[str, Any], context: Optional[Dict] = None
    ) -> ActionResponse:
        service = entities.get("service_type", "").lower()

        for svc_name, svc_info in self.data["services"].items():
            if svc_name in service or service in svc_name:
                response = (
                    f"El {svc_name} está ubicado en {svc_info['ubicacion']} "
                    f"y su horario es {svc_info['horario']}. "
                    "¿Necesita algo más?"
                )
                return ActionResponse(
                    action_type="inquiry",
                    success=True,
                    response_text=response,
                    data={"service": svc_name},
                )

        services_list = ", ".join(self.data["services"].keys())
        response = (
            f"En {self.business_name} contamos con los siguientes servicios: "
            f"{services_list}. ¿Sobre cuál le gustaría más información?"
        )

        return ActionResponse(
            action_type="inquiry",
            success=True,
            response_text=response,
            data={},
        )

    async def _handle_complaint(
        self, entities: Dict[str, Any], context: Optional[Dict] = None
    ) -> ActionResponse:
        complaint_type = entities.get("complaint_type", "su inconveniente")
        room = entities.get("room_number", "")

        response = (
            f"Lamento mucho la situación con {complaint_type}. "
            "He registrado su queja y nuestro equipo de mantenimiento "
            "será notificado de inmediato."
        )
        if room:
            response += f" Enviaremos personal a la habitación {room} lo antes posible."
        response += " ¿Hay algo más en lo que pueda ayudarle?"

        return ActionResponse(
            action_type="complaint",
            success=True,
            response_text=response,
            data={"complaint": complaint_type, "room": room},
        )

    async def _handle_booking(
        self, entities: Dict[str, Any], context: Optional[Dict] = None
    ) -> ActionResponse:
        date = entities.get("date", "")
        room_type = entities.get("service_type", "")

        available = [
            f"{num} ({info['type']}, ${info['price']}/noche)"
            for num, info in self.data["rooms"].items()
            if info["status"] == "disponible"
        ]

        response = (
            f"Con gusto le ayudo con su reservación. "
            f"Actualmente tenemos {len(available)} habitaciones disponibles: "
            f"{', '.join(available)}. "
            "¿Cuál le interesa y para qué fechas?"
        )

        return ActionResponse(
            action_type="booking",
            success=True,
            response_text=response,
            data={"date": date, "available": len(available)},
        )

    async def _handle_transfer(
        self, entities: Dict[str, Any], context: Optional[Dict] = None
    ) -> ActionResponse:
        return ActionResponse(
            action_type="transfer",
            success=True,
            response_text=(
                "Entendido, lo transfiero con un agente de recepción. "
                "Por favor espere un momento en la línea."
            ),
            data={"transfer_to": "reception"},
        )

    async def _handle_greeting(
        self, entities: Dict[str, Any], context: Optional[Dict] = None
    ) -> ActionResponse:
        return ActionResponse(
            action_type="greeting",
            success=True,
            response_text=self.get_welcome_message(),
            data={},
        )

    async def _handle_farewell(
        self, entities: Dict[str, Any], context: Optional[Dict] = None
    ) -> ActionResponse:
        return ActionResponse(
            action_type="farewell",
            success=True,
            response_text=(
                f"¡Gracias por comunicarse con {self.business_name}! "
                "Que tenga un excelente día. ¡Hasta pronto!"
            ),
            data={},
        )

    async def _handle_default(
        self, entities: Dict[str, Any], context: Optional[Dict] = None
    ) -> ActionResponse:
        return ActionResponse(
            action_type="general",
            success=True,
            response_text=(
                "Entendido. ¿Podría darme más detalles sobre lo que necesita? "
                "Puedo ayudarle con check-in, check-out, servicio a la habitación, "
                "información de servicios o cualquier otra consulta."
            ),
            data={},
        )
