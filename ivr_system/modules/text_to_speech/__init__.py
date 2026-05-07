"""
Módulo de conversión Text-to-Speech (TTS)
Convierte respuestas de texto a audio
"""

import asyncio
import logging
import os
import time
from typing import Optional
from abc import ABC, abstractmethod
import random
from datetime import datetime
from pathlib import Path

from ...models.schemas import TTSRequest, TTSResponse
from ...config import settings


logger = logging.getLogger(__name__)


class TTSProvider(ABC):
    """
    Clase abstracta para proveedores de Text-to-Speech
    Define interfaz para todos los proveedores TTS
    """

    @abstractmethod
    async def synthesize(self, request: TTSRequest) -> TTSResponse:
        """
        Sintetizar texto a voz
        
        Args:
            request: TTSRequest con parámetros
            
        Returns:
            TTSResponse con audio generado
        """
        pass


class MockTTSProvider(TTSProvider):
    """
    Provider de TTS simulado (mock) para desarrollo.
    Simula generación de voz sin necesidad de API externa.
    """

    def __init__(self):
        """Inicializar provider mock de TTS"""
        self.logger = logging.getLogger(__name__)
        self.logger.info("Inicializado MockTTSProvider para TTS simulado")
        self.audio_counter = 0

    async def synthesize(self, request: TTSRequest) -> TTSResponse:
        """
        Simular síntesis de texto a voz
        
        Args:
            request: TTSRequest con texto
            
        Returns:
            TTSResponse con audio simulado
        """
        try:
            # Simular tiempo de procesamiento
            processing_time = random.uniform(0.8, 2.0) * 1000
            
            # Simular duración del audio (aproximadamente 150ms por palabra)
            words = len(request.text.split())
            duration_seconds = (words * 150) / 1000
            
            # Generar ruta de audio simulada
            self.audio_counter += 1
            audio_url = (
                f"/audio/mock/{request.call_id}_{self.audio_counter}.mp3"
            )
            
            self.logger.info(
                f"TTS simulado - Call: {request.call_id}, "
                f"Texto: {request.text[:50]}..., "
                f"Duración: {duration_seconds:.2f}s"
            )
            
            response = TTSResponse(
                call_id=request.call_id,
                audio_url=audio_url,
                audio_format="mp3",
                duration_seconds=duration_seconds,
                processing_time_ms=processing_time
            )
            
            return response
            
        except Exception as e:
            self.logger.error(f"Error en TTS: {str(e)}", exc_info=True)
            raise


class EdgeTTSProvider(TTSProvider):
    """
    Provider de TTS usando Microsoft Edge TTS (gratis, sin API key).
    Voces neurales de alta calidad en español mexicano.
    Requiere: pip install edge-tts
    """

    # Voces disponibles en español mexicano
    VOICES = {
        "es-MX-female": "es-MX-DaliaNeural",
        "es-MX-male": "es-MX-JorgeNeural",
        "es-ES-female": "es-ES-ElviraNeural",
        "es-ES-male": "es-ES-AlvaroNeural",
    }

    def __init__(self, voice: str = "es-MX-DaliaNeural", output_dir: str = "audio_output"):
        """
        Inicializar Edge TTS Provider.

        Args:
            voice: Nombre de la voz a usar
            output_dir: Directorio donde guardar los archivos de audio
        """
        self.logger = logging.getLogger(__name__)
        self.voice = voice
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.audio_counter = 0
        self._pygame_initialized = False

        try:
            import edge_tts
            self.edge_tts = edge_tts
            self.logger.info(
                "EdgeTTSProvider inicializado: voz=%s, output=%s",
                voice, output_dir
            )
        except ImportError:
            self.logger.error(
                "edge-tts no instalado. Instala: pip install edge-tts"
            )
            self.edge_tts = None

    def _init_pygame(self):
        """Inicializar pygame mixer para reproducción de audio."""
        if not self._pygame_initialized:
            try:
                import pygame
                pygame.mixer.init()
                self._pygame_initialized = True
            except ImportError:
                self.logger.warning(
                    "pygame no instalado — no se puede reproducir audio. "
                    "Instala: pip install pygame"
                )
            except Exception as e:
                self.logger.warning("Error inicializando pygame: %s", e)

    async def synthesize(self, request: TTSRequest) -> TTSResponse:
        """
        Sintetizar texto a voz usando Edge TTS.

        Args:
            request: TTSRequest con texto

        Returns:
            TTSResponse con ruta al archivo de audio generado
        """
        if self.edge_tts is None:
            raise RuntimeError(
                "edge-tts no disponible. Instala: pip install edge-tts"
            )

        try:
            start_time = time.perf_counter()

            # Generar nombre de archivo
            self.audio_counter += 1
            filename = f"tts_{request.call_id}_{self.audio_counter}.mp3"
            filepath = self.output_dir / filename

            # Sanitizar texto para Edge TTS
            clean_text = self._sanitize_text(request.text)

            if not clean_text:
                raise ValueError("Texto vacío después de sanitizar")

            # Generar audio con Edge TTS
            communicate = self.edge_tts.Communicate(
                text=clean_text,
                voice=self.voice,
            )
            await communicate.save(str(filepath))

            processing_time_ms = (time.perf_counter() - start_time) * 1000

            # Estimar duración (~150ms por palabra)
            words = len(request.text.split())
            duration_seconds = (words * 150) / 1000

            self.logger.info(
                "TTS generado: %s (%.0fms, ~%.1fs audio)",
                filename, processing_time_ms, duration_seconds
            )

            return TTSResponse(
                call_id=request.call_id,
                audio_url=str(filepath),
                audio_format="mp3",
                duration_seconds=duration_seconds,
                processing_time_ms=processing_time_ms,
            )

        except Exception as e:
            self.logger.error("Error en Edge TTS: %s", str(e), exc_info=True)
            raise

    @staticmethod
    def _sanitize_text(text: str) -> str:
        """
        Limpiar texto para Edge TTS.

        Elimina caracteres problemáticos que causan
        'No audio received' en la API de Edge.
        """
        import re

        # Reemplazar caracteres problemáticos
        text = text.replace('"', '').replace('"', '').replace('"', '')
        text = text.replace("'", "'").replace("'", "'")
        text = text.replace("—", ", ").replace("–", ", ")
        text = text.replace("…", "...")

        # Eliminar emojis y caracteres Unicode raros
        text = re.sub(
            r'[\U0001F600-\U0001F64F'
            r'\U0001F300-\U0001F5FF'
            r'\U0001F680-\U0001F6FF'
            r'\U0001F1E0-\U0001F1FF'
            r'\U00002702-\U000027B0'
            r'\U0001f900-\U0001f9FF'
            r'\U00002600-\U000026FF]+',
            '', text
        )

        # Normalizar espacios
        text = re.sub(r'\s+', ' ', text).strip()

        # Limitar longitud (Edge TTS puede fallar con textos muy largos)
        if len(text) > 500:
            # Cortar en la última oración completa antes de 500 chars
            cut = text[:500].rfind('.')
            if cut > 100:
                text = text[:cut + 1]
            else:
                text = text[:500] + "."

        return text

    async def speak(self, text: str, call_id: str = "live") -> TTSResponse:
        """
        Sintetizar y reproducir audio inmediatamente.

        Genera el audio con Edge TTS y lo reproduce por las bocinas.

        Args:
            text: Texto a convertir a voz
            call_id: ID de la llamada

        Returns:
            TTSResponse con información del audio
        """
        from ...models.schemas import TTSRequest

        request = TTSRequest(call_id=call_id, text=text)
        response = await self.synthesize(request)

        # Reproducir el audio
        await self._play_audio(response.audio_url)

        return response

    async def _play_audio(self, filepath: str):
        """
        Reproducir un archivo de audio por las bocinas.

        Args:
            filepath: Ruta al archivo MP3
        """
        self._init_pygame()

        try:
            import pygame

            def _play():
                pygame.mixer.music.load(filepath)
                pygame.mixer.music.play()
                while pygame.mixer.music.get_busy():
                    pygame.time.wait(100)

            await asyncio.to_thread(_play)

        except ImportError:
            self.logger.warning(
                "No se puede reproducir audio sin pygame. "
                "Audio guardado en: %s", filepath
            )
        except Exception as e:
            self.logger.error("Error reproduciendo audio: %s", str(e))


class GoogleTTSProvider(TTSProvider):
    """
    Provider de TTS usando Google Cloud Text-to-Speech (implementación futura).
    Requiere: pip install google-cloud-texttospeech
    """

    def __init__(self, project_id: Optional[str] = None):
        """
        Inicializar Google TTS Provider
        
        Args:
            project_id: ID del proyecto Google Cloud
        """
        self.logger = logging.getLogger(__name__)
        self.project_id = project_id
        
        try:
            from google.cloud import texttospeech
            self.client = texttospeech.TextToSpeechClient()
            self.logger.info("Google Text-to-Speech client inicializado")
        except ImportError:
            self.logger.error("google-cloud-texttospeech no instalado")
            self.client = None

    async def synthesize(self, request: TTSRequest) -> TTSResponse:
        """
        Sintetizar texto usando Google TTS
        
        Args:
            request: TTSRequest
            
        Returns:
            TTSResponse
        """
        if self.client is None:
            raise RuntimeError("Google TTS cliente no disponible")
        
        # Implementación futura
        raise NotImplementedError(
            "Google TTS Provider aún no implementado. "
            "Usar MockTTSProvider para desarrollo."
        )


class AzureTTSProvider(TTSProvider):
    """
    Provider de TTS usando Microsoft Azure (implementación futura).
    Requiere: pip install azure-cognitiveservices-speech
    """

    def __init__(self, subscription_key: Optional[str] = None, region: str = "westeurope"):
        """
        Inicializar Azure TTS Provider
        
        Args:
            subscription_key: Clave de suscripción de Azure
            region: Región de Azure
        """
        self.logger = logging.getLogger(__name__)
        self.subscription_key = subscription_key
        self.region = region
        
        try:
            import azure.cognitiveservices.speech as speechsdk
            self.speech_config = speechsdk.SpeechConfig(
                subscription=subscription_key, region=region
            )
            self.logger.info(f"Azure TTS inicializado en región {region}")
        except ImportError:
            self.logger.error("azure-cognitiveservices-speech no instalado")

    async def synthesize(self, request: TTSRequest) -> TTSResponse:
        """
        Sintetizar con Azure TTS (implementación futura)
        
        Args:
            request: TTSRequest
            
        Returns:
            TTSResponse
        """
        raise NotImplementedError("Azure TTS Provider aún no implementado")


class gTTSProvider(TTSProvider):
    """
    Provider de TTS usando gTTS (implementación alternativa simple).
    Requiere: pip install gtts
    """

    def __init__(self):
        """Inicializar gTTS Provider"""
        self.logger = logging.getLogger(__name__)
        
        try:
            from gtts import gTTS
            self.gtts = gTTS
            self.logger.info("gTTS inicializado")
        except ImportError:
            self.logger.error("gtts no instalado")
            self.gtts = None

    async def synthesize(self, request: TTSRequest) -> TTSResponse:
        """
        Sintetizar con gTTS
        
        Args:
            request: TTSRequest
            
        Returns:
            TTSResponse
        """
        if self.gtts is None:
            raise RuntimeError("gTTS no disponible")
        
        # Implementación futura
        raise NotImplementedError("gTTS Provider aún no completamente implementado")


def get_tts_provider(provider_name: str = "mock") -> TTSProvider:
    """
    Factory function para obtener el provider de TTS configurado
    
    Args:
        provider_name: Nombre del provider ('mock', 'edge', 'google', 'azure', 'gtts')
        
    Returns:
        Instancia del provider solicitado
        
    Raises:
        ValueError: Si el provider no es soportado
    """
    logger.info(f"Obteniendo TTS provider: {provider_name}")
    
    if provider_name == "mock":
        return MockTTSProvider()
    elif provider_name == "edge":
        voice = getattr(settings, 'TTS_VOICE', 'es-MX-DaliaNeural')
        return EdgeTTSProvider(voice=voice)
    elif provider_name == "google":
        return GoogleTTSProvider()
    elif provider_name == "azure":
        return AzureTTSProvider()
    elif provider_name == "gtts":
        return gTTSProvider()
    else:
        raise ValueError(f"TTS Provider no soportado: {provider_name}")
