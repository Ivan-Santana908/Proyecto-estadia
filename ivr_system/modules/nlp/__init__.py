"""
Módulo de Procesamiento de Lenguaje Natural (NLP)
Interpreta intenciones y extrae entidades del texto
"""

import logging
import re
from typing import List, Optional, Dict, Tuple
from abc import ABC, abstractmethod

from ...models.schemas import IntentResult, Entity, IntentEnum


logger = logging.getLogger(__name__)


class NLPEngine(ABC):
    """
    Clase abstracta para motores de NLP.
    Define interfaz para reconocimiento de intenciones.
    """

    @abstractmethod
    async def process_text(self, text: str, language: str = "es") -> IntentResult:
        """
        Procesar texto y detectar intención
        
        Args:
            text: Texto a procesar
            language: Código de idioma
            
        Returns:
            IntentResult con intención y entidades
        """
        pass


class RuleBasedNLPEngine(NLPEngine):
    """
    Motor de NLP basado en reglas.
    Simple pero efectivo para casos de uso específicos.
    Ideal para MVP y pruebas.
    """

    # Palabras clave por intención (en español)
    INTENT_PATTERNS = {
        IntentEnum.CHECK_IN: {
            "keywords": [
                r"check\s*-?\s*in", r"check\s*in", r"entrar",
                r"registr(ar|arse)", r"llegad(a|o)",
                r"habitación", r"cuarto", r"room",
                r"bienvenida", r"ingreso"
            ],
            "confidence_base": 0.85,
            "requires_entities": ["room_number"]
        },
        IntentEnum.CHECK_OUT: {
            "keywords": [
                r"check\s*-?\s*out", r"checkout", r"salida",
                r"me voy", r"marcharse", r"irme",
                r"liberar\s+habitación", r"desocupar",
                r"factura", r"cuenta"
            ],
            "confidence_base": 0.88,
            "requires_entities": []
        },
        IntentEnum.ROOM_SERVICE: {
            "keywords": [
                r"servicio\s+a\s+la\s+habitación",
                r"room\s+service", r"comida", r"bebida",
                r"desayuno", r"cena", r"almuerzo",
                r"minib(a|á)r", r"servicio", r"quiero\s+(comer|beber|pedir)"
            ],
            "confidence_base": 0.80,
            "requires_entities": []
        },
        IntentEnum.RECEPTION: {
            "keywords": [
                r"recepción", r"recepcionista", r"conserje",
                r"información", r"ayuda", r"atención",
                r"personal", r"empleado"
            ],
            "confidence_base": 0.82,
            "requires_entities": []
        },
        IntentEnum.COMPLAINT: {
            "keywords": [
                r"queja", r"quejar", r"problema",
                r"no\s+funciona", r"roto", r"avería",
                r"aire\s+acondicionado", r"calefacción",
                r"ruido", r"molestia", r"inconveniente",
                r"insatisfecho", r"disgustado"
            ],
            "confidence_base": 0.83,
            "requires_entities": []
        },
        IntentEnum.INQUIRY: {
            "keywords": [
                r"¿.*\?", r"cuál", r"qué", r"cuándo", r"dónde", r"cómo",
                r"horario", r"horario", r"abre", r"cierra",
                r"información", r"me gustaría\s+saber",
                r"quisiera\s+saber"
            ],
            "confidence_base": 0.75,
            "requires_entities": []
        },
        IntentEnum.BOOKING: {
            "keywords": [
                r"reserv", r"booking", r"agendar", r"cita",
                r"futura", r"próxima\s+noche", r"mañana",
                r"fecha", r"otra\s+habitación"
            ],
            "confidence_base": 0.80,
            "requires_entities": ["date"]
        }
    }

    # Patrones de entidades (regex)
    ENTITY_PATTERNS = {
        "room_number": {
            "patterns": [r"habitación\s+(\d+)", r"room\s+(\d+)", r"#?(\d{3})"],
            "type": "room_number"
        },
        "phone_number": {
            "patterns": [r"(\d{9})", r"\+?34[\s-]?(\d{9})"],
            "type": "phone_number"
        },
        "date": {
            "patterns": [
                r"(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})",
                r"(mañana)", r"(próxima\s+noche)", r"(hoy)"
            ],
            "type": "date"
        },
        "person_name": {
            "patterns": [r"me llamo\s+([A-Za-z]+)", r"soy\s+([A-Za-z]+)"],
            "type": "person_name"
        }
    }

    def __init__(self):
        """Inicializar el motor de NLP basado en reglas"""
        self.logger = logging.getLogger(__name__)
        self.logger.info("Inicializado RuleBasedNLPEngine")

    async def process_text(self, text: str, language: str = "es") -> IntentResult:
        """
        Procesar texto y detectar intención basada en reglas
        
        Args:
            text: Texto a analizar
            language: Idioma del texto
            
        Returns:
            IntentResult con intención, entidades y confianza
        """
        try:
            text_lower = text.lower()
            
            # Paso 1: Detectar intención
            detected_intent, confidence = await self._detect_intent(text_lower)
            
            # Paso 2: Extraer entidades
            entities = await self._extract_entities(text_lower)
            
            # Paso 3: Validar entidades requeridas
            required_entities = self.INTENT_PATTERNS[detected_intent].get("requires_entities", [])
            entity_types = {e.type for e in entities}
            
            if required_entities:
                missing = set(required_entities) - entity_types
                if missing:
                    # Reducir confianza si faltan entidades requeridas
                    confidence *= 0.7
            
            # Log
            self.logger.info(
                f"NLP Process - Intención: {detected_intent}, "
                f"Confianza: {confidence:.2f}, "
                f"Entidades: {len(entities)}"
            )
            
            return IntentResult(
                intent=detected_intent,
                confidence=min(confidence, 1.0),
                entities=entities,
                raw_text=text,
                language=language
            )
            
        except Exception as e:
            self.logger.error(f"Error procesando texto NLP: {str(e)}", exc_info=True)
            return IntentResult(
                intent=IntentEnum.UNKNOWN,
                confidence=0.0,
                entities=[],
                raw_text=text,
                language=language
            )

    async def _detect_intent(self, text: str) -> Tuple[IntentEnum, float]:
        """
        Detectar intención del texto mediante coincidencia de palabras clave
        
        Args:
            text: Texto en minúsculas
            
        Returns:
            Tupla (IntentEnum, confidence)
        """
        best_intent = IntentEnum.UNKNOWN
        best_confidence = 0.0
        
        for intent, patterns in self.INTENT_PATTERNS.items():
            keywords = patterns["keywords"]
            confidence_base = patterns["confidence_base"]
            
            # Contar coincidencias
            matches = 0
            for keyword_pattern in keywords:
                if re.search(keyword_pattern, text, re.IGNORECASE):
                    matches += 1
            
            if matches > 0:
                # Calcular confianza basada en número de coincidencias
                confidence = min(confidence_base + (matches * 0.05), 1.0)
                
                if confidence > best_confidence:
                    best_confidence = confidence
                    best_intent = intent
        
        return best_intent, best_confidence

    async def _extract_entities(self, text: str) -> List[Entity]:
        """
        Extraer entidades del texto
        
        Args:
            text: Texto a analizar
            
        Returns:
            Lista de entidades encontradas
        """
        entities = []
        
        for entity_key, entity_config in self.ENTITY_PATTERNS.items():
            patterns = entity_config["patterns"]
            entity_type = entity_config["type"]
            
            for pattern in patterns:
                matches = re.finditer(pattern, text, re.IGNORECASE)
                for match in matches:
                    # Usar el grupo 1 si existe, sino el match completo
                    value = match.group(1) if match.groups() else match.group(0)
                    
                    entity = Entity(
                        type=entity_type,
                        value=value.strip(),
                        confidence=0.95
                    )
                    
                    # Evitar duplicados
                    if entity not in entities:
                        entities.append(entity)
        
        return entities


class SpacyNLPEngine(NLPEngine):
    """
    Motor de NLP usando spaCy (futuro)
    Más potente que reglas, requiere modelo entrenado
    
    Instalación: pip install spacy
    Modelo: python -m spacy download es_core_news_sm
    """

    def __init__(self, model_name: str = "es_core_news_sm"):
        """
        Inicializar motor spaCy
        
        Args:
            model_name: Nombre del modelo spaCy
        """
        self.logger = logging.getLogger(__name__)
        self.model_name = model_name
        
        try:
            import spacy
            self.nlp = spacy.load(model_name)
            self.logger.info(f"Modelo spaCy cargado: {model_name}")
        except Exception as e:
            self.logger.error(f"Error cargando modelo spaCy: {e}")
            self.nlp = None

    async def process_text(self, text: str, language: str = "es") -> IntentResult:
        """
        Procesar con spaCy (implementación futura)
        
        Args:
            text: Texto
            language: Idioma
            
        Returns:
            IntentResult
        """
        if self.nlp is None:
            raise RuntimeError("Modelo spaCy no disponible")
        
        # Implementación futura con análisis más sofisticado
        raise NotImplementedError("spaCyNLPEngine aún no implementado")


def get_nlp_engine(engine_type: str = "rule_based") -> NLPEngine:
    """
    Factory function para obtener el motor de NLP
    
    Args:
        engine_type: Tipo de motor ('rule_based', 'spacy', 'ollama')
        
    Returns:
        Instancia del motor NLP
        
    Raises:
        ValueError: Si el tipo no es soportado
    """
    logger.info(f"Obteniendo NLP Engine: {engine_type}")
    
    if engine_type == "rule_based":
        return RuleBasedNLPEngine()
    elif engine_type == "ollama":
        try:
            from .ai_engine import OllamaNLPEngine
            from ...config import settings

            return OllamaNLPEngine(
                base_url=settings.OLLAMA_BASE_URL,
                model=settings.OLLAMA_MODEL,
                industry_type=settings.INDUSTRY_TYPE,
                business_name=settings.BUSINESS_NAME,
                timeout=settings.OLLAMA_TIMEOUT,
            )
        except Exception as e:
            logger.warning(
                "No se pudo inicializar Ollama NLP (%s), usando RuleBasedNLPEngine",
                str(e),
            )
            return RuleBasedNLPEngine()
    elif engine_type == "spacy":
        return SpacyNLPEngine()
    else:
        raise ValueError(f"NLP Engine no soportado: {engine_type}")
