"""
Plugin de Industria: Genérico.

Plugin configurable que funciona para cualquier tipo de negocio.
Proporciona funcionalidades básicas de IVR: saludo, FAQ,
agenda de citas, transferencia a humano.
"""

import logging
from typing import Dict, Any, Optional

from . import IndustryPlugin
from ..models.schemas import IntentEnum, ActionResponse


logger = logging.getLogger(__name__)


class GenericPlugin(IndustryPlugin):
    """Plugin genérico para cualquier negocio."""

    def __init__(self, business_name: str = "Mi Negocio"):
        self.business_name = business_name
        self.logger = logging.getLogger(__name__)

    @property
    def name(self) -> str:
        return f"Genérico - {self.business_name}"

    @property
    def industry_type(self) -> str:
        return "generic"

    def get_welcome_message(self) -> str:
        return (
            f"Gracias por llamar a {self.business_name}. "
            "¿En qué puedo ayudarle? Puedo atender consultas generales, "
            "agendar citas, o transferirlo con un agente."
        )

    def get_system_prompt(self, business_name: str) -> str:
        return ""

    async def handle_action(
        self,
        intent: IntentEnum,
        entities: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> ActionResponse:
        """Ejecutar acción genérica."""

        handlers = {
            IntentEnum.GREETING: self._handle_greeting,
            IntentEnum.FAREWELL: self._handle_farewell,
            IntentEnum.GENERAL_INQUIRY: self._handle_inquiry,
            IntentEnum.INQUIRY: self._handle_inquiry,
            IntentEnum.APPOINTMENT: self._handle_appointment,
            IntentEnum.TRANSFER_AGENT: self._handle_transfer,
            IntentEnum.COMPLAINT: self._handle_complaint,
            IntentEnum.PRODUCT_SEARCH: self._handle_product,
            IntentEnum.AVAILABILITY_CHECK: self._handle_product,
            IntentEnum.PRICE_INQUIRY: self._handle_product,
            IntentEnum.STORE_LOCATION: self._handle_location,
        }

        handler = handlers.get(intent, self._handle_default)
        return await handler(entities, context)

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
                "Fue un placer atenderle. ¡Que tenga un excelente día!"
            ),
            data={},
        )

    async def _handle_inquiry(
        self, entities: Dict[str, Any], context: Optional[Dict] = None
    ) -> ActionResponse:
        return ActionResponse(
            action_type="general_inquiry",
            success=True,
            response_text=(
                "Entendido. Le proporcionaré la información que necesita. "
                "¿Podría ser más específico con su consulta para poder "
                "ayudarle mejor?"
            ),
            data={},
        )

    async def _handle_appointment(
        self, entities: Dict[str, Any], context: Optional[Dict] = None
    ) -> ActionResponse:
        date = entities.get("date", "")
        person = entities.get("person_name", "")

        response = "Con gusto le agendo una cita."
        if date:
            response += f" Para la fecha {date}."
        if person:
            response += f" A nombre de {person}."
        response += (
            " Para confirmar la cita necesitaré su nombre completo "
            "y un número de contacto. ¿Me los podría proporcionar?"
        )

        return ActionResponse(
            action_type="appointment",
            success=True,
            response_text=response,
            data={"date": date, "person": person},
        )

    async def _handle_transfer(
        self, entities: Dict[str, Any], context: Optional[Dict] = None
    ) -> ActionResponse:
        return ActionResponse(
            action_type="transfer",
            success=True,
            response_text=(
                "Entendido, lo transfiero con un agente disponible. "
                "Por favor espere un momento en la línea."
            ),
            data={"transfer_to": "agent"},
        )

    async def _handle_complaint(
        self, entities: Dict[str, Any], context: Optional[Dict] = None
    ) -> ActionResponse:
        return ActionResponse(
            action_type="complaint",
            success=True,
            response_text=(
                "Lamento la situación. Su comentario es muy importante "
                "para nosotros. He registrado su queja y un supervisor "
                "se comunicará con usted lo antes posible. "
                "¿Hay algo más en lo que pueda ayudarle?"
            ),
            data={},
        )

    async def _handle_product(
        self, entities: Dict[str, Any], context: Optional[Dict] = None
    ) -> ActionResponse:
        product = entities.get("product_name", "")
        return ActionResponse(
            action_type="product_inquiry",
            success=True,
            response_text=(
                f"Entendido, déjeme consultar la información sobre {product}. "
                "¿Podría darme más detalles sobre lo que necesita?"
            ) if product else (
                "¿Qué producto o servicio está buscando? "
                "Con gusto le ayudo a encontrar lo que necesita."
            ),
            data={"product": product},
        )

    async def _handle_location(
        self, entities: Dict[str, Any], context: Optional[Dict] = None
    ) -> ActionResponse:
        return ActionResponse(
            action_type="store_location",
            success=True,
            response_text=(
                f"Puede encontrarnos en nuestra ubicación principal. "
                "¿Desea que le proporcione la dirección completa y horarios?"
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
                "¿Podría darme más detalles sobre lo que necesita? "
                "Estoy aquí para ayudarle con cualquier consulta."
            ),
            data={},
        )
