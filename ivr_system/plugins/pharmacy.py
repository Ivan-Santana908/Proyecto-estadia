"""
Plugin de Industria: Farmacia.

Maneja intenciones específicas de una farmacia:
búsqueda de medicamentos, consulta de precios, disponibilidad,
ubicación de sucursales, y transferencia a farmacéutico.
Incluye catálogo simulado de productos.
"""

import logging
from typing import Dict, Any, Optional, List

from . import IndustryPlugin
from ..models.schemas import IntentEnum, ActionResponse


logger = logging.getLogger(__name__)


# Base de datos simulada de la farmacia
PHARMACY_DATA = {
    "products": {
        "paracetamol": {
            "nombre": "Paracetamol",
            "presentaciones": [
                {"dosis": "500mg", "tipo": "tabletas", "cantidad": 20, "precio": 45, "stock": 150},
                {"dosis": "500mg", "tipo": "jarabe", "cantidad": "120ml", "precio": 85, "stock": 30},
                {"dosis": "750mg", "tipo": "tabletas", "cantidad": 10, "precio": 65, "stock": 80},
            ],
        },
        "ibuprofeno": {
            "nombre": "Ibuprofeno",
            "presentaciones": [
                {"dosis": "400mg", "tipo": "tabletas", "cantidad": 20, "precio": 55, "stock": 120},
                {"dosis": "600mg", "tipo": "tabletas", "cantidad": 10, "precio": 70, "stock": 45},
                {"dosis": "200mg", "tipo": "suspensión", "cantidad": "120ml", "precio": 95, "stock": 25},
            ],
        },
        "amoxicilina": {
            "nombre": "Amoxicilina",
            "presentaciones": [
                {"dosis": "500mg", "tipo": "cápsulas", "cantidad": 15, "precio": 120, "stock": 60},
                {"dosis": "250mg", "tipo": "suspensión", "cantidad": "75ml", "precio": 150, "stock": 20},
            ],
        },
        "omeprazol": {
            "nombre": "Omeprazol",
            "presentaciones": [
                {"dosis": "20mg", "tipo": "cápsulas", "cantidad": 14, "precio": 85, "stock": 90},
                {"dosis": "40mg", "tipo": "cápsulas", "cantidad": 14, "precio": 130, "stock": 40},
            ],
        },
        "aspirina": {
            "nombre": "Aspirina",
            "presentaciones": [
                {"dosis": "500mg", "tipo": "tabletas", "cantidad": 20, "precio": 35, "stock": 200},
                {"dosis": "100mg", "tipo": "tabletas", "cantidad": 28, "precio": 60, "stock": 100},
            ],
        },
        "loratadina": {
            "nombre": "Loratadina",
            "presentaciones": [
                {"dosis": "10mg", "tipo": "tabletas", "cantidad": 10, "precio": 40, "stock": 75},
                {"dosis": "5mg/5ml", "tipo": "jarabe", "cantidad": "60ml", "precio": 65, "stock": 35},
            ],
        },
        "metformina": {
            "nombre": "Metformina",
            "presentaciones": [
                {"dosis": "500mg", "tipo": "tabletas", "cantidad": 30, "precio": 90, "stock": 55},
                {"dosis": "850mg", "tipo": "tabletas", "cantidad": 30, "precio": 120, "stock": 40},
            ],
        },
        "losartan": {
            "nombre": "Losartán",
            "presentaciones": [
                {"dosis": "50mg", "tipo": "tabletas", "cantidad": 30, "precio": 110, "stock": 50},
                {"dosis": "100mg", "tipo": "tabletas", "cantidad": 30, "precio": 160, "stock": 30},
            ],
        },
    },
    "branches": {
        "centro": {
            "nombre": "Sucursal Centro",
            "direccion": "Av. Juárez #123, Col. Centro",
            "telefono": "555-100-2000",
            "horario": "8:00 AM - 10:00 PM",
        },
        "norte": {
            "nombre": "Sucursal Norte",
            "direccion": "Blvd. Independencia #456, Col. Norte",
            "telefono": "555-100-3000",
            "horario": "8:00 AM - 9:00 PM",
        },
        "sur": {
            "nombre": "Sucursal Sur",
            "direccion": "Av. Universidad #789, Col. Sur",
            "telefono": "555-100-4000",
            "horario": "9:00 AM - 8:00 PM",
        },
    },
}


class PharmacyPlugin(IndustryPlugin):
    """Plugin para farmacias con catálogo de medicamentos."""

    def __init__(self, business_name: str = "Farmacia Demo"):
        self.business_name = business_name
        self.data = PHARMACY_DATA
        self.logger = logging.getLogger(__name__)

    @property
    def name(self) -> str:
        return f"Farmacia - {self.business_name}"

    @property
    def industry_type(self) -> str:
        return "pharmacy"

    def get_welcome_message(self) -> str:
        return (
            f"Gracias por llamar a {self.business_name}. "
            "¿En qué puedo ayudarle? Puedo buscar medicamentos, "
            "consultar precios y disponibilidad, o darle información "
            "sobre nuestras sucursales."
        )

    def get_system_prompt(self, business_name: str) -> str:
        return ""

    async def handle_action(
        self,
        intent: IntentEnum,
        entities: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> ActionResponse:
        """Ejecutar acción específica de farmacia."""

        handlers = {
            IntentEnum.PRODUCT_SEARCH: self._handle_product_search,
            IntentEnum.AVAILABILITY_CHECK: self._handle_availability,
            IntentEnum.PRICE_INQUIRY: self._handle_price,
            IntentEnum.STORE_LOCATION: self._handle_location,
            IntentEnum.TRANSFER_AGENT: self._handle_transfer,
            IntentEnum.GREETING: self._handle_greeting,
            IntentEnum.FAREWELL: self._handle_farewell,
            IntentEnum.GENERAL_INQUIRY: self._handle_general,
            IntentEnum.COMPLAINT: self._handle_complaint,
        }

        handler = handlers.get(intent, self._handle_default)
        return await handler(entities, context)

    # =========================================================================
    # HELPERS
    # =========================================================================

    def _find_product(self, query: str) -> Optional[Dict[str, Any]]:
        """Buscar un producto en el catálogo por nombre parcial."""
        query_lower = query.lower().strip()
        for key, product in self.data["products"].items():
            if key in query_lower or query_lower in key:
                return product
            if product["nombre"].lower() in query_lower or query_lower in product["nombre"].lower():
                return product
        return None

    def _format_presentations(self, product: Dict[str, Any]) -> str:
        """Formatear las presentaciones de un producto para lectura por voz."""
        lines = []
        for p in product["presentaciones"]:
            stock_text = "disponible" if p["stock"] > 0 else "agotado"
            lines.append(
                f"{p['dosis']} en {p['tipo']} ({p['cantidad']} unidades) "
                f"a ${p['precio']} — {stock_text}"
            )
        return "; ".join(lines)

    # =========================================================================
    # HANDLERS POR INTENCIÓN
    # =========================================================================

    async def _handle_product_search(
        self, entities: Dict[str, Any], context: Optional[Dict] = None
    ) -> ActionResponse:
        product_name = entities.get("product_name", "")

        product = self._find_product(product_name)

        if product:
            presentations = self._format_presentations(product)
            response = (
                f"Sí, tenemos {product['nombre']}. "
                f"Contamos con las siguientes presentaciones: {presentations}. "
                "¿Cuál le interesa?"
            )
        else:
            # Listar productos disponibles como sugerencia
            available = ", ".join(
                p["nombre"] for p in self.data["products"].values()
            )
            if product_name:
                response = (
                    f"Lo siento, no encontré '{product_name}' en nuestro catálogo. "
                    f"Algunos medicamentos que tenemos son: {available}. "
                    "¿Le interesa alguno de estos?"
                )
            else:
                response = (
                    f"Tenemos los siguientes medicamentos: {available}. "
                    "¿Cuál busca?"
                )

        return ActionResponse(
            action_type="product_search",
            success=product is not None,
            response_text=response,
            data={"product": product_name, "found": product is not None},
        )

    async def _handle_availability(
        self, entities: Dict[str, Any], context: Optional[Dict] = None
    ) -> ActionResponse:
        product_name = entities.get("product_name", "")
        dosage = entities.get("dosage", "")

        product = self._find_product(product_name)

        if product:
            # Filtrar por dosis si se especificó
            if dosage:
                matching = [
                    p for p in product["presentaciones"]
                    if dosage.lower() in p["dosis"].lower()
                ]
            else:
                matching = product["presentaciones"]

            in_stock = [p for p in matching if p["stock"] > 0]

            if in_stock:
                details = "; ".join(
                    f"{p['dosis']} ({p['stock']} en existencia)"
                    for p in in_stock
                )
                response = (
                    f"Sí, tenemos {product['nombre']} disponible: {details}. "
                    "¿Desea que se lo aparte?"
                )
            else:
                response = (
                    f"Lo siento, {product['nombre']}"
                )
                if dosage:
                    response += f" en {dosage}"
                response += (
                    " está agotado en esta sucursal. "
                    "Le recomiendo consultar en nuestra sucursal Centro "
                    "al 555-100-2000 donde podrían tener stock."
                )
        else:
            response = (
                f"No encontré '{product_name}' en nuestro catálogo. "
                "¿Podría darme el nombre exacto del medicamento?"
            )

        return ActionResponse(
            action_type="availability_check",
            success=True,
            response_text=response,
            data={"product": product_name, "dosage": dosage},
        )

    async def _handle_price(
        self, entities: Dict[str, Any], context: Optional[Dict] = None
    ) -> ActionResponse:
        product_name = entities.get("product_name", "")
        dosage = entities.get("dosage", "")

        product = self._find_product(product_name)

        if product:
            if dosage:
                matching = [
                    p for p in product["presentaciones"]
                    if dosage.lower() in p["dosis"].lower()
                ]
            else:
                matching = product["presentaciones"]

            if matching:
                prices = "; ".join(
                    f"{p['dosis']} en {p['tipo']}: ${p['precio']}"
                    for p in matching
                )
                response = (
                    f"Los precios de {product['nombre']} son: {prices}. "
                    "¿Le gustaría agregar algo a su pedido?"
                )
            else:
                response = (
                    f"No tenemos {product['nombre']} en la presentación de {dosage}. "
                    f"Las presentaciones disponibles son: "
                    f"{self._format_presentations(product)}"
                )
        else:
            response = (
                f"No encontré '{product_name}'. ¿Podría repetir el nombre del medicamento?"
            )

        return ActionResponse(
            action_type="price_inquiry",
            success=True,
            response_text=response,
            data={"product": product_name},
        )

    async def _handle_location(
        self, entities: Dict[str, Any], context: Optional[Dict] = None
    ) -> ActionResponse:
        branch_name = entities.get("branch_name", "").lower()

        # Buscar sucursal específica
        for key, branch in self.data["branches"].items():
            if key in branch_name or branch_name in key:
                response = (
                    f"La {branch['nombre']} está ubicada en "
                    f"{branch['direccion']}. "
                    f"Teléfono: {branch['telefono']}. "
                    f"Horario: {branch['horario']}. "
                    "¿Necesita algo más?"
                )
                return ActionResponse(
                    action_type="store_location",
                    success=True,
                    response_text=response,
                    data={"branch": key},
                )

        # Listar todas las sucursales
        branches_info = []
        for branch in self.data["branches"].values():
            branches_info.append(
                f"{branch['nombre']} en {branch['direccion']}, "
                f"horario {branch['horario']}"
            )

        response = (
            f"Contamos con {len(self.data['branches'])} sucursales: "
            f"{'; '.join(branches_info)}. "
            "¿Cuál le queda más cerca?"
        )

        return ActionResponse(
            action_type="store_location",
            success=True,
            response_text=response,
            data={"branches": list(self.data["branches"].keys())},
        )

    async def _handle_transfer(
        self, entities: Dict[str, Any], context: Optional[Dict] = None
    ) -> ActionResponse:
        return ActionResponse(
            action_type="transfer",
            success=True,
            response_text=(
                "Entendido, lo comunico con nuestro farmacéutico de guardia. "
                "Por favor espere un momento en la línea."
            ),
            data={"transfer_to": "pharmacist"},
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
                f"¡Gracias por llamar a {self.business_name}! "
                "Recuerde que estamos para servirle. ¡Que se mejore pronto!"
            ),
            data={},
        )

    async def _handle_general(
        self, entities: Dict[str, Any], context: Optional[Dict] = None
    ) -> ActionResponse:
        return ActionResponse(
            action_type="general_inquiry",
            success=True,
            response_text=(
                f"En {self.business_name} ofrecemos medicamentos, "
                "productos de cuidado personal y servicio de farmacia clínica. "
                "Nuestro horario es de 8:00 AM a 10:00 PM. "
                "¿En qué más puedo ayudarle?"
            ),
            data={},
        )

    async def _handle_complaint(
        self, entities: Dict[str, Any], context: Optional[Dict] = None
    ) -> ActionResponse:
        complaint_type = entities.get("complaint_type", "su inconveniente")
        return ActionResponse(
            action_type="complaint",
            success=True,
            response_text=(
                f"Lamento mucho {complaint_type}. Su comentario es muy "
                "importante para nosotros. Registraré su queja y un supervisor "
                "se comunicará con usted. ¿Hay algo más en lo que pueda ayudarle?"
            ),
            data={"complaint": complaint_type},
        )

    async def _handle_default(
        self, entities: Dict[str, Any], context: Optional[Dict] = None
    ) -> ActionResponse:
        return ActionResponse(
            action_type="general",
            success=True,
            response_text=(
                "¿Podría darme más detalles? Puedo ayudarle a buscar "
                "medicamentos, consultar precios, verificar disponibilidad "
                "o darle información sobre nuestras sucursales."
            ),
            data={},
        )
