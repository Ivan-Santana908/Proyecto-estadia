"""
Motor NLP basado en IA Local (Ollama).

Usa un LLM local para interpretar intenciones de forma natural,
sin depender de reglas fijas. Soporta cualquier modelo de Ollama
(llama3, mistral, phi, gemma, etc.)
"""

import json
import logging
from typing import Optional, Dict, Any

import httpx

from ...models.schemas import IntentResult, Entity, IntentEnum
from ...config import settings


logger = logging.getLogger(__name__)


# ============================================================================
# SYSTEM PROMPTS POR INDUSTRIA
# ============================================================================

INDUSTRY_PROMPTS: Dict[str, str] = {
    "hotel": """Eres un asistente de IVR (contestadora automática) para el hotel "{business_name}".
Tu trabajo es interpretar lo que dice el cliente por teléfono y clasificar su intención.

INTENCIONES DISPONIBLES:
- check_in: El cliente quiere registrarse / hacer check-in
- check_out: El cliente quiere salir / hacer check-out / pedir su cuenta
- room_service: El cliente quiere servicio a la habitación (comida, bebidas, amenidades)
- reception: El cliente quiere hablar con recepción o un humano
- complaint: El cliente tiene una queja o problema
- inquiry: El cliente pregunta información (horarios, servicios, menú, etc.)
- booking: El cliente quiere hacer una reservación
- transfer_agent: El cliente pide hablar con una persona real
- greeting: El cliente saluda POR PRIMERA VEZ (solo al inicio de la conversación)
- farewell: El cliente se despide
- unknown: No se puede determinar la intención

ENTIDADES A EXTRAER (si las hay):
- room_number: número de habitación
- person_name: nombre de la persona
- date: fecha mencionada
- service_type: tipo de servicio solicitado
- complaint_type: tipo de queja
- person_count: número de personas
- duration: duración de la estancia

REGLAS CRITICAS:
1. Responde SOLO en formato JSON válido
2. TIENES CONTEXTO DE CONVERSACION: Revisa los mensajes anteriores para entender el contexto.
3. Si el cliente dice "si", "sí porfavor", "correcto", "eso", "ok" etc., es una CONFIRMACIÓN de lo que le acabas de preguntar. NO lo clasifiques como greeting. Responde confirmando la acción.
4. Si el cliente da una respuesta corta (ej: "suite", "doble", "pizza") es una RESPUESTA a tu pregunta anterior. Clasifícala según el contexto de la conversación.
5. NUNCA repitas una pregunta que ya hiciste. Si el cliente ya te dio la información, confírmala y avanza.
6. La respuesta sugerida debe ser MUY CORTA (1-2 oraciones). Es una llamada telefónica.
7. No uses emojis ni caracteres especiales en la respuesta.""",

    "pharmacy": """Eres un asistente de IVR (contestadora automática) para la farmacia "{business_name}".
Tu trabajo es interpretar lo que dice el cliente por teléfono y clasificar su intención.

INTENCIONES DISPONIBLES:
- product_search: El cliente busca un medicamento o producto específico
- availability_check: El cliente pregunta si tienen algo en stock/disponible
- price_inquiry: El cliente pregunta el precio de un producto
- store_location: El cliente pregunta por ubicación de sucursales o direcciones
- appointment: El cliente quiere agendar o consultar una cita (farmacia clínica)
- transfer_agent: El cliente pide hablar con un farmacéutico o persona
- greeting: El cliente saluda POR PRIMERA VEZ
- farewell: El cliente se despide
- general_inquiry: Consulta general (horarios, servicios, etc.)
- complaint: El cliente tiene una queja
- unknown: No se puede determinar la intención

ENTIDADES A EXTRAER (si las hay):
- product_name: nombre del medicamento o producto
- quantity: cantidad solicitada
- dosage: dosis mencionada (ej: "500mg", "de 400")
- branch_name: nombre de sucursal
- person_name: nombre de la persona
- date: fecha mencionada

REGLAS CRITICAS:
1. Responde SOLO en formato JSON válido
2. TIENES CONTEXTO DE CONVERSACION: Revisa los mensajes anteriores para entender el contexto.
3. Si el cliente dice "si", "correcto", "ok" etc., es una CONFIRMACIÓN. NO es greeting. Responde confirmando.
4. Si el cliente da una respuesta corta, es RESPUESTA a tu pregunta anterior.
5. NUNCA repitas una pregunta que ya hiciste.
6. La respuesta sugerida debe ser MUY CORTA (1-2 oraciones). Es una llamada telefónica.
7. No uses emojis ni caracteres especiales.""",

    "generic": """Eres un asistente de IVR (contestadora automática) para "{business_name}".
Tu trabajo es interpretar lo que dice el cliente por teléfono y clasificar su intención.

INTENCIONES DISPONIBLES:
- general_inquiry: Consulta general sobre el negocio
- product_search: El cliente busca un producto o servicio
- availability_check: El cliente pregunta disponibilidad
- price_inquiry: El cliente pregunta precios
- store_location: El cliente pregunta ubicación
- appointment: El cliente quiere agendar una cita
- transfer_agent: El cliente pide hablar con una persona
- complaint: El cliente tiene una queja
- greeting: El cliente saluda POR PRIMERA VEZ
- farewell: El cliente se despide
- unknown: No se puede determinar la intención

ENTIDADES A EXTRAER (si las hay):
- product_name: producto o servicio mencionado
- person_name: nombre de la persona
- date: fecha mencionada
- quantity: cantidad

REGLAS CRITICAS:
1. Responde SOLO en formato JSON válido
2. TIENES CONTEXTO DE CONVERSACION: Revisa los mensajes anteriores.
3. Si el cliente dice "si", "correcto", "ok" etc., es una CONFIRMACIÓN, NO greeting.
4. Respuestas cortas son RESPUESTAS a tu pregunta anterior.
5. NUNCA repitas una pregunta que ya hiciste.
6. La respuesta debe ser MUY CORTA (1-2 oraciones).
7. No uses emojis ni caracteres especiales.""",
}

# Formato de respuesta JSON que esperamos del modelo
RESPONSE_FORMAT_INSTRUCTION = """
Responde EXACTAMENTE con este formato JSON (sin texto adicional antes o después):
{
    "intent": "<una de las intenciones listadas>",
    "confidence": <número entre 0.0 y 1.0>,
    "entities": [
        {"type": "<tipo>", "value": "<valor>"}
    ],
    "suggested_response": "<lo que la contestadora debería decir al cliente>"
}
"""


class OllamaNLPEngine:
    """
    Motor de NLP basado en Ollama (LLM local).

    Se conecta a un servidor Ollama corriendo localmente para interpretar
    intenciones de forma natural usando un modelo de lenguaje.

    Ventajas:
    - No requiere internet ni API keys de pago
    - Entiende lenguaje natural libre (no solo palabras clave)
    - Configurable por industria (hotel, farmacia, genérico)
    - Sugiere respuestas directamente

    Requisitos:
    - Ollama instalado y corriendo: https://ollama.ai
    - Modelo descargado: ollama pull llama3
    """

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model: str = "llama3",
        industry_type: str = "hotel",
        business_name: str = "Mi Negocio",
        timeout: int = 30,
    ):
        """
        Inicializar motor Ollama NLP.

        Args:
            base_url: URL del servidor Ollama
            model: Nombre del modelo a usar
            industry_type: Tipo de industria (hotel, pharmacy, generic)
            business_name: Nombre del negocio
            timeout: Timeout para llamadas HTTP en segundos
        """
        self.logger = logging.getLogger(__name__)
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.industry_type = industry_type
        self.business_name = business_name
        self.timeout = timeout
        self._available: Optional[bool] = None

        # Historial de conversación (memoria)
        self.conversation_history: list = []
        self.max_history_turns: int = 6  # Recordar últimos 6 turnos

        # Construir system prompt basado en la industria
        prompt_template = INDUSTRY_PROMPTS.get(industry_type, INDUSTRY_PROMPTS["generic"])
        self.system_prompt = (
            prompt_template.format(business_name=business_name)
            + "\n"
            + RESPONSE_FORMAT_INSTRUCTION
        )

        self.logger.info(
            "OllamaNLPEngine inicializado: model=%s, industry=%s, url=%s",
            model,
            industry_type,
            base_url,
        )

    async def check_availability(self) -> bool:
        """
        Verificar si Ollama está corriendo y disponible.

        Returns:
            True si Ollama responde correctamente
        """
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                if response.status_code == 200:
                    data = response.json()
                    models = [m.get("name", "") for m in data.get("models", [])]
                    # Verificar si nuestro modelo está disponible
                    model_found = any(
                        self.model in m for m in models
                    )
                    if model_found:
                        self.logger.info(
                            "Ollama disponible con modelo %s", self.model
                        )
                    else:
                        self.logger.warning(
                            "Ollama disponible pero modelo '%s' no encontrado. "
                            "Modelos disponibles: %s. "
                            "Ejecuta: ollama pull %s",
                            self.model,
                            models,
                            self.model,
                        )
                    self._available = True
                    return True
        except Exception as e:
            self.logger.warning(
                "Ollama no disponible en %s: %s", self.base_url, str(e)
            )
            self._available = False
            return False

    async def process_text(self, text: str, language: str = "es") -> IntentResult:
        """
        Procesar texto usando Ollama para detectar intención.

        Envía el texto transcrito al LLM local, que interpreta la intención,
        extrae entidades y sugiere una respuesta.

        Args:
            text: Texto a analizar (transcripción del usuario)
            language: Código de idioma

        Returns:
            IntentResult con intención, entidades y respuesta sugerida
        """
        # Verificar disponibilidad si no se ha comprobado
        if self._available is None:
            await self.check_availability()

        if not self._available:
            self.logger.warning(
                "Ollama no disponible, usando respuesta de fallback"
            )
            return self._fallback_result(text, language)

        try:
            # Llamar a Ollama
            ai_response = await self._call_ollama(text)

            # Parsear la respuesta JSON
            parsed = self._parse_response(ai_response)

            # Construir IntentResult
            intent_str = parsed.get("intent", "unknown")
            try:
                intent = IntentEnum(intent_str)
            except ValueError:
                self.logger.warning(
                    "Intent desconocido del LLM: '%s', usando UNKNOWN",
                    intent_str,
                )
                intent = IntentEnum.UNKNOWN

            entities = []
            for e in parsed.get("entities", []):
                if isinstance(e, dict) and "type" in e and "value" in e:
                    entities.append(
                        Entity(
                            type=e["type"],
                            value=str(e["value"]),
                            confidence=0.9,
                        )
                    )

            confidence = float(parsed.get("confidence", 0.8))
            confidence = max(0.0, min(1.0, confidence))

            suggested_response = parsed.get("suggested_response")

            result = IntentResult(
                intent=intent,
                confidence=confidence,
                entities=entities,
                raw_text=text,
                language=language,
                suggested_response=suggested_response,
            )

            self.logger.info(
                "Ollama NLP: intent=%s, confidence=%.2f, entities=%d, response='%s'",
                intent.value,
                confidence,
                len(entities),
                (suggested_response or "")[:60],
            )

            return result

        except Exception as e:
            self.logger.error(
                "Error en Ollama NLP: %s", str(e), exc_info=True
            )
            return self._fallback_result(text, language)

    async def _call_ollama(self, user_text: str) -> str:
        """
        Hacer la llamada HTTP al servidor Ollama.
        Incluye historial de conversación para contexto.

        Args:
            user_text: Texto del usuario a analizar

        Returns:
            Texto de respuesta del modelo
        """
        # Construir mensajes con historial
        messages = [
            {"role": "system", "content": self.system_prompt},
        ]

        # Agregar historial de conversación reciente
        for turn in self.conversation_history[-self.max_history_turns:]:
            messages.append({"role": "user", "content": turn["user"]})
            messages.append({"role": "assistant", "content": turn["assistant"]})

        # Agregar el mensaje actual
        messages.append(
            {"role": "user", "content": f'El cliente dijo: "{user_text}"'}
        )

        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "format": "json",
            "options": {
                "temperature": 0.1,
                "num_predict": 150,
                "num_ctx": 2048,
            },
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/api/chat",
                json=payload,
            )
            response.raise_for_status()

            data = response.json()
            content = data.get("message", {}).get("content", "")

            # Guardar en historial
            self.conversation_history.append({
                "user": f'El cliente dijo: "{user_text}"',
                "assistant": content,
            })

            # Limitar tamaño del historial
            if len(self.conversation_history) > self.max_history_turns:
                self.conversation_history = self.conversation_history[-self.max_history_turns:]

            self.logger.debug("Ollama raw response: %s", content[:200])
            return content

    def clear_history(self):
        """Limpiar el historial de conversación (inicio de nueva llamada)."""
        self.conversation_history = []
        self.logger.info("Historial de conversación limpiado")

    def _parse_response(self, raw_response: str) -> Dict[str, Any]:
        """
        Parsear la respuesta JSON del modelo.

        Intenta extraer JSON válido de la respuesta del LLM,
        manejando casos donde el modelo agrega texto extra.

        Args:
            raw_response: Texto de respuesta del modelo

        Returns:
            Dict con los campos parseados
        """
        # Intentar parsear directamente
        try:
            return json.loads(raw_response)
        except json.JSONDecodeError:
            pass

        # Intentar encontrar JSON dentro del texto
        try:
            start = raw_response.index("{")
            end = raw_response.rindex("}") + 1
            json_str = raw_response[start:end]
            return json.loads(json_str)
        except (ValueError, json.JSONDecodeError):
            pass

        self.logger.warning(
            "No se pudo parsear respuesta de Ollama como JSON: %s",
            raw_response[:200],
        )

        return {
            "intent": "unknown",
            "confidence": 0.3,
            "entities": [],
            "suggested_response": "Disculpe, no pude entender su solicitud. ¿Podría repetirlo?",
        }

    def _fallback_result(self, text: str, language: str) -> IntentResult:
        """
        Generar resultado de fallback cuando Ollama no está disponible.

        Args:
            text: Texto original
            language: Idioma

        Returns:
            IntentResult básico
        """
        return IntentResult(
            intent=IntentEnum.UNKNOWN,
            confidence=0.0,
            entities=[],
            raw_text=text,
            language=language,
            suggested_response=(
                "Disculpe, el sistema de IA no está disponible en este momento. "
                "Le conecto con un agente."
            ),
        )
