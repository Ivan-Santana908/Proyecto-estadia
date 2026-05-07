"""
Sistema de Plugins por Industria.

Permite configurar el comportamiento del IVR según el tipo de negocio
(hotel, farmacia, genérico, etc.) sin cambiar el código core.

Cambiar industria es tan simple como: INDUSTRY_TYPE=pharmacy en .env
"""

import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional

from ..models.schemas import IntentEnum, IntentResult, ActionResponse


logger = logging.getLogger(__name__)


class IndustryPlugin(ABC):
    """
    Clase base para plugins de industria.

    Cada plugin define:
    - Mensaje de bienvenida
    - System prompt para la IA
    - Cómo manejar cada intención
    - Datos de ejemplo para demos
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Nombre del plugin"""
        pass

    @property
    @abstractmethod
    def industry_type(self) -> str:
        """Tipo de industria (hotel, pharmacy, generic)"""
        pass

    @abstractmethod
    def get_welcome_message(self) -> str:
        """Mensaje de bienvenida que la contestadora dice al contestar"""
        pass

    @abstractmethod
    def get_system_prompt(self, business_name: str) -> str:
        """System prompt para la IA, personalizado con el nombre del negocio"""
        pass

    @abstractmethod
    async def handle_action(
        self,
        intent: IntentEnum,
        entities: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> ActionResponse:
        """
        Manejar una acción basada en la intención detectada.

        Args:
            intent: Intención detectada por NLP
            entities: Entidades extraídas
            context: Contexto de la sesión

        Returns:
            ActionResponse con resultado y texto de respuesta
        """
        pass

    def get_available_intents(self) -> List[str]:
        """Lista de intenciones que este plugin maneja"""
        return [i.value for i in IntentEnum]


def get_plugin(industry_type: str, business_name: str = "Mi Negocio") -> "IndustryPlugin":
    """
    Factory para obtener el plugin de industria correcto.

    Args:
        industry_type: Tipo de industria ('hotel', 'pharmacy', 'generic')
        business_name: Nombre del negocio

    Returns:
        Instancia del plugin correspondiente
    """
    logger.info("Cargando plugin de industria: %s (%s)", industry_type, business_name)

    if industry_type == "hotel":
        from .hotel import HotelPlugin
        return HotelPlugin(business_name)
    elif industry_type == "pharmacy":
        from .pharmacy import PharmacyPlugin
        return PharmacyPlugin(business_name)
    elif industry_type == "generic":
        from .generic import GenericPlugin
        return GenericPlugin(business_name)
    else:
        logger.warning(
            "Plugin '%s' no encontrado, usando genérico", industry_type
        )
        from .generic import GenericPlugin
        return GenericPlugin(business_name)
