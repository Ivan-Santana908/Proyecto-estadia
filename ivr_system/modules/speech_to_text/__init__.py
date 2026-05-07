"""
Módulo de conversión Speech-to-Text (STT)
Procesa archivos de audio y convierte a texto
"""

import asyncio
import logging
import random
import shutil
import time
from abc import ABC, abstractmethod
from collections import deque
from pathlib import Path
from typing import Optional, Any, AsyncGenerator

import numpy as np

from ...models.schemas import STTRequest, STTResponse
from ...config import settings


logger = logging.getLogger(__name__)


class STTProvider(ABC):
    """
    Clase abstracta para proveedores de Speech-to-Text
    Define la interfaz que deben cumplir todos los proveedores
    """

    @abstractmethod
    async def transcribe(self, request: STTRequest) -> STTResponse:
        """
        Transcribir audio a texto
        
        Args:
            request: STTRequest con parámetros
            
        Returns:
            STTResponse con resultado transcrito
        """
        pass


class MockSTTProvider(STTProvider):
    """
    Provider de STT simulado (mock) para desarrollo y pruebas.
    Simula reconocimiento de voz sin necesidad de Whisper.
    """

    # Base de datos simulada de frases reconocidas
    MOCK_RESPONSES = {
        "check-in": {
            "text": "Quiero hacer check-in en la habitación 304",
            "confidence": 0.95
        },
        "check-out": {
            "text": "Deseo hacer check-out ahora",
            "confidence": 0.92
        },
        "room_service": {
            "text": "Necesito servicio a la habitación, comida por favor",
            "confidence": 0.88
        },
        "reception": {
            "text": "Necesito hablar con recepción",
            "confidence": 0.93
        },
        "complaint": {
            "text": "Tengo una queja sobre el aire acondicionado",
            "confidence": 0.89
        },
        "inquiry": {
            "text": "¿Cuál es el horario del restaurante?",
            "confidence": 0.91
        }
    }

    def __init__(self):
        """Inicializar el provider mock de STT"""
        self.logger = logging.getLogger(__name__)
        self.logger.info("Inicializado MockSTTProvider para STT simulado")

    async def transcribe(self, request: STTRequest) -> STTResponse:
        """
        Simular transcripción de audio.
        En desarrollo, retorna una frase simulada aleatoria.
        
        Args:
            request: STTRequest con datos de audio
            
        Returns:
            STTResponse con transcripción simulada
            
        Raises:
            ValueError: Si el archivo de audio no existe
        """
        try:
            # Simular tiempo de procesamiento
            processing_time = random.uniform(0.5, 2.5) * 1000
            
            # Seleccionar una respuesta mock aleatoria
            response_key = random.choice(list(self.MOCK_RESPONSES.keys()))
            mock_data = self.MOCK_RESPONSES[response_key]
            
            # Log de información
            self.logger.info(
                f"STT simulado - Call: {request.call_id}, "
                f"Texto: {mock_data['text']}, "
                f"Confianza: {mock_data['confidence']}"
            )
            
            # Crear respuesta
            response = STTResponse(
                call_id=request.call_id,
                text=mock_data["text"],
                confidence=mock_data["confidence"],
                language=request.language or "es",
                processing_time_ms=processing_time
            )
            
            return response
            
        except Exception as e:
            self.logger.error(f"Error en STT: {str(e)}", exc_info=True)
            raise


class WhisperSTTProvider(STTProvider):
    """
    Provider de STT usando OpenAI Whisper para pruebas locales.
    Requiere: pip install openai-whisper
    """

    def __init__(self, model_name: str = "base", device: str = "auto", use_fp16: bool = False):
        """
        Inicializar Whisper STT Provider
        
        Args:
            model_name: Modelo de Whisper (tiny, base, small, medium, large)
            device: Dispositivo ('cpu', 'cuda' o 'auto')
        """
        self.logger = logging.getLogger(__name__)
        self.model_name = model_name
        self.device = device
        self.use_fp16 = use_fp16
        self.whisper = None
        self.model = None
        
        try:
            import whisper

            self.whisper = whisper
            resolved_device = self._resolve_device(device)
            self.model = whisper.load_model(model_name, device=resolved_device)
            self.device = resolved_device
            self.logger.info(
                "Modelo Whisper cargado: %s en %s",
                model_name,
                resolved_device,
            )
        except ImportError:
            self.logger.error(
                "Whisper no instalado. Instala: pip install openai-whisper"
            )
        except Exception as exc:
            self.logger.error(
                "No se pudo inicializar Whisper (%s): %s",
                model_name,
                str(exc),
                exc_info=True,
            )

        # Cargar Silero VAD (detección inteligente de voz)
        self.vad_model = None
        self._vad_threshold = getattr(settings, 'VAD_CONFIDENCE_THRESHOLD', 0.5)
        try:
            import torch
            self.vad_model, _ = torch.hub.load(
                'snakers4/silero-vad', 'silero_vad', trust_repo=True,
            )
            self.vad_model.eval()
            self.logger.info(
                "Silero VAD cargado (threshold=%.2f)", self._vad_threshold
            )
        except Exception as exc:
            self.logger.warning(
                "Silero VAD no disponible, usando detección por energía: %s",
                str(exc),
            )

    def _resolve_device(self, requested_device: str) -> str:
        """
        Resolver el dispositivo de ejecución de forma segura.
        """
        if requested_device != "auto":
            return requested_device

        try:
            import torch

            return "cuda" if torch.cuda.is_available() else "cpu"
        except Exception:
            return "cpu"

    def _validate_audio_file(self, audio_file_path: str) -> Path:
        """
        Validar que el archivo de audio exista y sea accesible.
        """
        audio_path = Path(audio_file_path)

        if not audio_path.exists():
            raise FileNotFoundError(f"No existe el archivo de audio: {audio_file_path}")

        if not audio_path.is_file():
            raise ValueError(f"La ruta no apunta a un archivo válido: {audio_file_path}")

        if audio_path.stat().st_size <= 0:
            raise ValueError(f"El archivo de audio está vacío: {audio_file_path}")

        return audio_path

    def _load_audio_for_transcription(self, audio_path: Path) -> np.ndarray:
        """
        Cargar audio para Whisper evitando dependencias externas cuando es posible.

        - WAV/FLAC: se leen directo con soundfile.
        - Otros formatos: requieren ffmpeg porque Whisper usa su backend de carga.
        """
        suffix = audio_path.suffix.lower()

        if suffix in {".wav", ".flac"}:
            try:
                import soundfile as sf

                audio_data, sample_rate = sf.read(str(audio_path), dtype="float32")
                audio_array = np.asarray(audio_data, dtype=np.float32)

                if audio_array.ndim > 1:
                    audio_array = np.mean(audio_array, axis=1)

                if sample_rate != 16000:
                    import librosa

                    audio_array = librosa.resample(
                        audio_array,
                        orig_sr=sample_rate,
                        target_sr=16000,
                    )

                return audio_array.astype(np.float32, copy=False)
            except ImportError:
                self.logger.warning(
                    "soundfile no está disponible, se usará el backend de Whisper para %s",
                    audio_path.name,
                )
            except Exception as exc:
                self.logger.warning(
                    "No se pudo leer %s directamente (%s), se intentará con Whisper",
                    audio_path.name,
                    str(exc),
                )

        if shutil.which("ffmpeg") is None:
            raise RuntimeError(
                "Whisper necesita ffmpeg para leer este formato de audio. "
                "Instala ffmpeg en Windows o usa un archivo .wav/.flac."
            )

        return str(audio_path)

    def _estimate_confidence(self, result: dict) -> float:
        """
        Estimar una confianza aproximada a partir de la salida de Whisper.
        """
        segments = result.get("segments") or []
        if not segments:
            return 0.8

        avg_logprob_values = [
            segment.get("avg_logprob")
            for segment in segments
            if segment.get("avg_logprob") is not None
        ]

        if not avg_logprob_values:
            return 0.8

        avg_logprob = sum(avg_logprob_values) / len(avg_logprob_values)
        normalized = 1.0 / (1.0 + pow(2.71828, -(avg_logprob + 1.0)))
        return max(0.0, min(1.0, round(normalized, 3)))

    def _audio_metrics(self, audio_input: Any) -> tuple[np.ndarray, float, float]:
        """
        Convertir el audio a un vector numérico y calcular energía básica.
        """
        audio_array = np.asarray(audio_input, dtype=np.float32).flatten()

        if audio_array.size == 0:
            return audio_array, 0.0, 0.0

        rms = float(np.sqrt(np.mean(np.square(audio_array))))
        peak = float(np.max(np.abs(audio_array)))
        return audio_array, rms, peak

    def _trim_and_normalize_audio(self, audio_input: Any) -> np.ndarray:
        """
        Reducir silencio alrededor de la voz y normalizar la señal cuando sea posible.
        """
        audio_array, rms, peak = self._audio_metrics(audio_input)

        if audio_array.size == 0:
            return audio_array

        if rms < settings.AUDIO_SPEECH_RMS_THRESHOLD and peak < settings.AUDIO_SPEECH_PEAK_THRESHOLD:
            return audio_array

        trimmed_audio = audio_array

        try:
            import librosa

            trimmed_audio, _ = librosa.effects.trim(
                audio_array,
                top_db=30,
            )
        except Exception:
            trimmed_audio = audio_array

        if trimmed_audio.size == 0:
            return trimmed_audio

        max_abs = float(np.max(np.abs(trimmed_audio)))
        if max_abs > 0:
            trimmed_audio = trimmed_audio / max_abs

        return trimmed_audio.astype(np.float32, copy=False)

    def _should_skip_audio(self, audio_input: Any) -> tuple[bool, float, float]:
        """
        Determinar si un bloque tiene suficiente energía como para transcribirlo.
        """
        _, rms, peak = self._audio_metrics(audio_input)
        should_skip = (
            settings.AUDIO_SKIP_SILENT_CHUNKS
            and rms < settings.AUDIO_SPEECH_RMS_THRESHOLD
            and peak < settings.AUDIO_SPEECH_PEAK_THRESHOLD
        )
        return should_skip, rms, peak

    async def _transcribe_in_thread(self, audio_file_path: str, language: str) -> dict:
        """
        Ejecutar la transcripción en un hilo para no bloquear el event loop.
        """
        return await asyncio.to_thread(
            self.model.transcribe,
            audio_file_path,
            language=language,
            fp16=self.use_fp16 and self.device == "cuda",
            verbose=False,
            condition_on_previous_text=False,
        )

    async def _transcribe_audio_input(
        self, audio_input: Any, language: str, initial_prompt: Optional[str] = None
    ) -> dict:
        """
        Ejecutar la transcripción sobre audio en memoria.

        Acepta un array de numpy o cualquier entrada compatible con Whisper.
        Si se proporciona initial_prompt, se usa como contexto para mejorar la precisión.
        """
        prompt = initial_prompt or settings.WHISPER_INITIAL_PROMPT
        return await asyncio.to_thread(
            self.model.transcribe,
            audio_input,
            language=language,
            fp16=self.use_fp16 and self.device == "cuda",
            verbose=False,
            condition_on_previous_text=False,
            initial_prompt=prompt,
        )

    async def transcribe(self, request: STTRequest) -> STTResponse:
        """
        Transcribir audio usando Whisper local.
        
        Args:
            request: STTRequest con ruta del audio
            
        Returns:
            STTResponse con transcripción
        """
        if self.model is None:
            raise RuntimeError(
                "Modelo Whisper no disponible. Instala openai-whisper y revisa la configuración."
            )

        try:
            audio_path = self._validate_audio_file(request.audio_file_path)
            language = request.language or "es"
            start_time = time.perf_counter()
            audio_input = self._load_audio_for_transcription(audio_path)

            result = await self._transcribe_in_thread(
                audio_input,
                language,
            )

            processing_time_ms = (time.perf_counter() - start_time) * 1000
            text = (result.get("text") or "").strip()
            confidence = self._estimate_confidence(result)
            
            response = STTResponse(
                call_id=request.call_id,
                text=text,
                confidence=confidence,
                language=language,
                processing_time_ms=processing_time_ms,
            )

            self.logger.info(
                "Whisper transcribió call_id=%s language=%s confidence=%.3f text=%s",
                request.call_id,
                language,
                confidence,
                text,
            )
            
            return response
            
        except Exception as e:
            self.logger.error(f"Error Whisper transcription: {str(e)}", exc_info=True)
            raise

    async def transcribe_audio_chunk(self, audio_input: Any, call_id: str, language: str = "es") -> STTResponse:
        """
        Transcribir un bloque de audio en memoria, útil para micrófono en tiempo casi real.
        """
        if self.model is None:
            raise RuntimeError(
                "Modelo Whisper no disponible. Instala openai-whisper y revisa la configuración."
            )

        try:
            start_time = time.perf_counter()
            should_skip, rms, peak = self._should_skip_audio(audio_input)

            if should_skip:
                processing_time_ms = (time.perf_counter() - start_time) * 1000
                self.logger.info(
                    "Bloque de audio omitido por bajo nivel call_id=%s rms=%.5f peak=%.5f",
                    call_id,
                    rms,
                    peak,
                )
                return STTResponse(
                    call_id=call_id,
                    text="",
                    confidence=0.0,
                    language=language,
                    processing_time_ms=processing_time_ms,
                )

            prepared_audio = self._trim_and_normalize_audio(audio_input)
            if prepared_audio.size == 0:
                processing_time_ms = (time.perf_counter() - start_time) * 1000
                return STTResponse(
                    call_id=call_id,
                    text="",
                    confidence=0.0,
                    language=language,
                    processing_time_ms=processing_time_ms,
                )

            result = await self._transcribe_audio_input(prepared_audio, language)
            processing_time_ms = (time.perf_counter() - start_time) * 1000
            text = (result.get("text") or "").strip()
            confidence = self._estimate_confidence(result)

            return STTResponse(
                call_id=call_id,
                text=text,
                confidence=confidence,
                language=language,
                processing_time_ms=processing_time_ms,
            )
        except Exception as e:
            self.logger.error(f"Error en transcripción de bloque: {str(e)}", exc_info=True)
            raise

    # =========================================================================
    # TRANSCRIPCIÓN EN TIEMPO REAL CON VAD
    # =========================================================================

    def _is_speech_frame(self, frame: np.ndarray) -> bool:
        """
        Determinar si un frame de audio contiene VOZ HUMANA.

        Usa Silero VAD (red neuronal) para distinguir voz de ruido ambiental.
        Fallback a detección por energía si Silero no está disponible.

        Args:
            frame: Array numpy con muestras de audio (16kHz float32)

        Returns:
            True si el frame contiene voz humana
        """
        if frame.size == 0:
            return False

        # Umbral adaptativo basado en el ruido de fondo observado.
        rms = float(np.sqrt(np.mean(np.square(frame))))
        peak = float(np.max(np.abs(frame)))
        adaptive_rms_threshold = max(
            settings.AUDIO_SPEECH_RMS_THRESHOLD,
            getattr(self, "_noise_floor_rms", 0.0) * settings.VAD_NOISE_MULTIPLIER,
        )

        # --- Silero VAD (inteligente) ---
        if self.vad_model is not None:
            try:
                import torch
                # Silero espera chunks de 512 muestras a 16kHz
                # Si el frame es más largo, tomar la probabilidad máxima
                tensor = torch.from_numpy(frame).float()
                if tensor.dim() > 1:
                    tensor = tensor.squeeze()

                # Procesar en chunks de 512
                chunk_size = 512
                max_prob = 0.0
                for i in range(0, len(tensor), chunk_size):
                    chunk = tensor[i:i + chunk_size]
                    if len(chunk) < chunk_size:
                        # Pad el último chunk si es más corto
                        chunk = torch.nn.functional.pad(chunk, (0, chunk_size - len(chunk)))
                    prob = self.vad_model(chunk, 16000).item()
                    max_prob = max(max_prob, prob)

                if max_prob >= self._vad_threshold:
                    return True

                return rms >= adaptive_rms_threshold or peak >= settings.AUDIO_SPEECH_PEAK_THRESHOLD

            except Exception as e:
                self.logger.debug("Silero VAD error, fallback a RMS: %s", e)

        # --- Fallback: detección por energía (simple) ---
        return (
            rms >= adaptive_rms_threshold
            or peak >= settings.AUDIO_SPEECH_PEAK_THRESHOLD
        )

    async def transcribe_stream(
        self,
        call_id: str = "live",
        language: str = "es",
        on_listening: Optional[Any] = None,
        on_processing: Optional[Any] = None,
    ) -> AsyncGenerator[STTResponse, None]:
        """
        Transcripción en tiempo real con detección automática de voz (VAD).

        Graba audio del micrófono de forma continua, detecta cuándo el usuario
        empieza y deja de hablar, y transcribe automáticamente cada frase.

        Flujo:
        1. Escucha continuamente en frames pequeños (30ms)
        2. Detecta inicio de voz (energía RMS > umbral)
        3. Acumula audio mientras hay voz
        4. Detecta fin de frase (silencio > VAD_SILENCE_THRESHOLD_SEC)
        5. Transcribe la frase acumulada con Whisper
        6. Yield el resultado y vuelve a escuchar

        Args:
            call_id: Identificador de la llamada/sesión
            language: Código de idioma para Whisper
            on_listening: Callback opcional cuando comienza a escuchar
            on_processing: Callback opcional cuando comienza a procesar

        Yields:
            STTResponse con cada frase transcrita
        """
        if self.model is None:
            raise RuntimeError(
                "Modelo Whisper no disponible. Instala openai-whisper."
            )

        try:
            import sounddevice as sd
        except ImportError:
            raise RuntimeError(
                "sounddevice no instalado. Instala: pip install sounddevice"
            )

        sample_rate = settings.AUDIO_SAMPLE_RATE
        channels = settings.AUDIO_CHANNELS
        frame_duration_ms = settings.VAD_FRAME_DURATION_MS
        frame_samples = int(sample_rate * frame_duration_ms / 1000)
        silence_threshold_sec = settings.VAD_SILENCE_THRESHOLD_SEC
        min_speech_sec = settings.VAD_MIN_SPEECH_SEC
        pre_roll_sec = settings.VAD_PRE_ROLL_SEC

        # Buffer circular para pre-roll (conservar audio previo al inicio de voz)
        pre_roll_frames = int(pre_roll_sec / (frame_duration_ms / 1000))
        pre_roll_buffer: deque[np.ndarray] = deque(maxlen=max(pre_roll_frames, 1))

        # Estado de la máquina de estados del VAD
        speech_buffer: list[np.ndarray] = []
        is_speaking = False
        silence_frames_count = 0
        silence_frames_limit = int(silence_threshold_sec / (frame_duration_ms / 1000))
        min_speech_frames = int(min_speech_sec / (frame_duration_ms / 1000))
        max_utterance_frames = int(settings.VAD_MAX_UTTERANCE_SEC / (frame_duration_ms / 1000))
        speech_frame_count = 0
        phrase_index = 0
        _notified_listening = False  # Para no repetir el callback
        self._noise_floor_rms = getattr(self, "_noise_floor_rms", 0.0)

        # Calibración rápida del ruido ambiente antes de iniciar la escucha real.
        try:
            calibration_frames = max(int(1.0 / (frame_duration_ms / 1000)), 1)
            calibration_rms_values: list[float] = []
            for _ in range(calibration_frames):
                frame = await _record_frame()
                if frame.size > 0:
                    calibration_rms_values.append(
                        float(np.sqrt(np.mean(np.square(frame))))
                    )

            if calibration_rms_values:
                self._noise_floor_rms = float(np.median(calibration_rms_values))
                self.logger.info(
                    "Calibración VAD completada: ruido base rms=%.5f",
                    self._noise_floor_rms,
                )
        except Exception as exc:
            self.logger.debug("No se pudo calibrar ruido ambiente: %s", exc)

        # Contexto acumulado para mejorar transcripciones sucesivas
        accumulated_context = settings.WHISPER_INITIAL_PROMPT

        self.logger.info(
            "Iniciando transcripción en tiempo real con VAD "
            "(silence=%.1fs, min_speech=%.1fs, pre_roll=%.1fs)",
            silence_threshold_sec,
            min_speech_sec,
            pre_roll_sec,
        )

        async def _record_frame() -> np.ndarray:
            """Grabar un solo frame de audio del micrófono."""
            def _capture() -> np.ndarray:
                audio = sd.rec(
                    frame_samples,
                    samplerate=sample_rate,
                    channels=channels,
                    dtype="float32",
                )
                sd.wait()
                return audio.flatten()

            return await asyncio.to_thread(_capture)

        try:
            while True:
                # Callback de escucha — solo UNA vez al cambiar a estado "esperando"
                if not is_speaking and not _notified_listening:
                    if on_listening:
                        if asyncio.iscoroutinefunction(on_listening):
                            await on_listening()
                        else:
                            on_listening()
                    _notified_listening = True

                # Grabar un frame
                frame = await _record_frame()
                has_speech = self._is_speech_frame(frame)

                if not is_speaking:
                    # --- ESTADO: ESPERANDO VOZ ---
                    pre_roll_buffer.append(frame)

                    if has_speech:
                        # Inicio de voz detectado
                        is_speaking = True
                        _notified_listening = False  # Reset para la próxima vez
                        silence_frames_count = 0
                        speech_frame_count = 1

                        # Agregar el pre-roll al buffer de habla
                        speech_buffer = list(pre_roll_buffer)
                        speech_buffer.append(frame)

                        self.logger.debug(
                            "Voz detectada — iniciando captura (pre-roll: %d frames)",
                            len(pre_roll_buffer),
                        )
                else:
                    # --- ESTADO: CAPTURANDO VOZ ---
                    speech_buffer.append(frame)

                    if has_speech:
                        speech_frame_count += 1
                        silence_frames_count = 0
                    else:
                        silence_frames_count += 1
                        # Actualizar ruido de fondo solo cuando no estamos hablando.
                        current_rms = float(np.sqrt(np.mean(np.square(frame))))
                        if current_rms > 0:
                            if self._noise_floor_rms <= 0:
                                self._noise_floor_rms = current_rms
                            else:
                                self._noise_floor_rms = (
                                    self._noise_floor_rms * 0.95
                                    + current_rms * 0.05
                                )

                    # ¿Fin de frase? (silencio prolongado)
                    forced_end = speech_frame_count >= max_utterance_frames
                    if silence_frames_count >= silence_frames_limit or forced_end:
                        is_speaking = False

                        # Verificar que hubo suficiente voz
                        if speech_frame_count < min_speech_frames:
                            self.logger.debug(
                                "Descartando audio corto (%d frames de voz, mínimo %d)",
                                speech_frame_count,
                                min_speech_frames,
                            )
                            speech_buffer.clear()
                            speech_frame_count = 0
                            pre_roll_buffer.clear()
                            continue

                        # Callback de procesamiento
                        if on_processing:
                            if asyncio.iscoroutinefunction(on_processing):
                                await on_processing()
                            else:
                                on_processing()

                        # Concatenar y transcribir
                        phrase_index += 1
                        full_audio = np.concatenate(speech_buffer)

                        # Preparar audio (trim + normalize)
                        prepared_audio = self._trim_and_normalize_audio(full_audio)

                        if prepared_audio.size > 0:
                            start_time = time.perf_counter()

                            result = await self._transcribe_audio_input(
                                prepared_audio,
                                language,
                                initial_prompt=accumulated_context,
                            )

                            processing_time_ms = (
                                time.perf_counter() - start_time
                            ) * 1000
                            text = (result.get("text") or "").strip()
                            confidence = self._estimate_confidence(result)

                            if text:
                                # Actualizar contexto acumulado con la última frase
                                accumulated_context = (
                                    f"{settings.WHISPER_INITIAL_PROMPT} {text}"
                                )

                                yield STTResponse(
                                    call_id=f"{call_id}-{phrase_index}",
                                    text=text,
                                    confidence=confidence,
                                    language=language,
                                    processing_time_ms=processing_time_ms,
                                )

                        # Resetear para la siguiente frase
                        speech_buffer.clear()
                        speech_frame_count = 0
                        silence_frames_count = 0
                        pre_roll_buffer.clear()

        except asyncio.CancelledError:
            self.logger.info("Transcripción en tiempo real cancelada")
        except Exception as e:
            self.logger.error(
                "Error en transcripción en tiempo real: %s", str(e), exc_info=True
            )
            raise


class GoogleSTTProvider(STTProvider):
    """
    Provider de STT usando Google Speech-to-Text (implementación futura).
    Requiere: pip install google-cloud-speech
    """
    
    def __init__(self, project_id: Optional[str] = None):
        """
        Inicializar Google STT Provider
        
        Args:
            project_id: ID del proyecto Google Cloud
        """
        self.logger = logging.getLogger(__name__)
        self.project_id = project_id
        
        try:
            from google.cloud import speech
            self.client = speech.SpeechClient()
            self.logger.info("Google Speech-to-Text client inicializado")
        except ImportError:
            self.logger.error("google-cloud-speech no instalado")
            self.client = None

    async def transcribe(self, request: STTRequest) -> STTResponse:
        """
        Transcribir audio usando Google Speech-to-Text
        
        Args:
            request: STTRequest
            
        Returns:
            STTResponse
        """
        if self.client is None:
            raise RuntimeError("Google Speech-to-Text cliente no disponible")
        
        # Implementación futura
        raise NotImplementedError(
            "Google STT Provider aún no implementado. "
            "Usar MockSTTProvider para desarrollo."
        )


def get_stt_provider(provider_name: str = "mock") -> STTProvider:
    """
    Factory function para obtener el provider de STT configurado
    
    Args:
        provider_name: Nombre del provider ('mock', 'whisper', 'google')
        
    Returns:
        Instancia del provider solicitado
        
    Raises:
        ValueError: Si el provider no es soportado
    """
    logger.info(f"Obteniendo STT provider: {provider_name}")
    
    if provider_name == "mock":
        return MockSTTProvider()
    elif provider_name == "whisper":
        try:
            from ...config import settings

            return WhisperSTTProvider(
                model_name=settings.WHISPER_MODEL,
                device=settings.WHISPER_DEVICE,
                use_fp16=settings.WHISPER_FP16,
            )
        except Exception:
            return WhisperSTTProvider(model_name="base", device="auto", use_fp16=False)
    elif provider_name == "google":
        return GoogleSTTProvider()
    else:
        raise ValueError(f"STT Provider no soportado: {provider_name}")
