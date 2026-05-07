"""
Configuración centralizada del sistema IVR
Gestiona variables de entorno y parámetros de configuración
"""

import os
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """
    Configuración de la aplicación usando Pydantic Settings.
    Lee variables de entorno y proporciona valores por defecto.
    """

    # Aplicación
    APP_NAME: str = "IVR Sistema Inteligente"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = Field(default=False, env="DEBUG")
    ENVIRONMENT: str = Field(default="development", env="ENVIRONMENT")

    # API
    API_HOST: str = Field(default="0.0.0.0", env="API_HOST")
    API_PORT: int = Field(default=8000, env="API_PORT")
    API_PREFIX: str = "/api/v1"

    # AMI (Asterisk Manager Interface)
    AMI_HOST: str = Field(default="localhost", env="AMI_HOST")
    AMI_PORT: int = Field(default=5038, env="AMI_PORT")
    AMI_USER: str = Field(default="admin", env="AMI_USER")
    AMI_PASSWORD: str = Field(default="admin", env="AMI_PASSWORD")
    AMI_ENABLED: bool = Field(default=False, env="AMI_ENABLED")

    # Base de Datos
    DATABASE_URL: str = Field(
        default="postgresql://user:password@localhost:5432/ivr_system",
        env="DATABASE_URL"
    )
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 40

    # Redis Cache
    REDIS_URL: str = Field(default="redis://localhost:6379/0", env="REDIS_URL")
    REDIS_ENABLED: bool = Field(default=False, env="REDIS_ENABLED")

    # Speech-to-Text
    STT_PROVIDER: str = Field(default="mock", env="STT_PROVIDER")  # mock, whisper, google
    WHISPER_MODEL: str = "base"  # tiny, base, small, medium, large
    WHISPER_DEVICE: str = Field(default="auto", env="WHISPER_DEVICE")  # auto, cpu, cuda
    WHISPER_FP16: bool = Field(default=False, env="WHISPER_FP16")
    STT_LANGUAGE: str = "es"  # Español por defecto

    # Text-to-Speech
    TTS_PROVIDER: str = Field(default="mock", env="TTS_PROVIDER")  # mock, google, azure
    TTS_LANGUAGE: str = "es-ES"
    TTS_VOICE: str = Field(
        default="es-MX-DaliaNeural",
        env="TTS_VOICE",
        description="Voz para Edge TTS (es-MX-DaliaNeural, es-MX-JorgeNeural)",
    )
    GOOGLE_CLOUD_PROJECT: Optional[str] = Field(default=None, env="GOOGLE_CLOUD_PROJECT")
    GOOGLE_APPLICATION_CREDENTIALS: Optional[str] = Field(
        default=None, env="GOOGLE_APPLICATION_CREDENTIALS"
    )

    # NLP Configuration
    NLP_MODEL: str = "es_core_news_sm"  # Modelo spaCy
    NLP_CONFIDENCE_THRESHOLD: float = 0.5
    NLP_ENGINE: str = Field(
        default="rule_based",
        env="NLP_ENGINE",
        description="Motor NLP: rule_based, ollama",
    )

    # IA Local (Ollama)
    OLLAMA_BASE_URL: str = Field(
        default="http://localhost:11434",
        env="OLLAMA_BASE_URL",
        description="URL del servidor Ollama local",
    )
    OLLAMA_MODEL: str = Field(
        default="llama3",
        env="OLLAMA_MODEL",
        description="Modelo de Ollama a usar (llama3, mistral, phi, etc.)",
    )
    OLLAMA_TIMEOUT: int = Field(
        default=30,
        env="OLLAMA_TIMEOUT",
        description="Timeout en segundos para llamadas a Ollama",
    )

    # Industria / Contexto del negocio
    INDUSTRY_TYPE: str = Field(
        default="hotel",
        env="INDUSTRY_TYPE",
        description="Tipo de industria: hotel, pharmacy, generic",
    )
    BUSINESS_NAME: str = Field(
        default="Mi Negocio",
        env="BUSINESS_NAME",
        description="Nombre del negocio para mensajes personalizados",
    )

    # APIs Externas
    PMS_API_BASE_URL: str = Field(default="http://localhost:3000", env="PMS_API_BASE_URL")
    PMS_API_KEY: Optional[str] = Field(default=None, env="PMS_API_KEY")
    PMS_API_TIMEOUT: int = 30

    # Telefonía
    CALL_MAX_TURNS: int = 10  # Máximo de turnos en una conversación
    CALL_TIMEOUT: int = 600  # Máximo segundos por llamada
    AUDIO_SAMPLE_RATE: int = 16000
    AUDIO_CHANNELS: int = 1
    AUDIO_SPEECH_RMS_THRESHOLD: float = Field(
        default=0.012,
        env="AUDIO_SPEECH_RMS_THRESHOLD",
    )
    AUDIO_SPEECH_PEAK_THRESHOLD: float = Field(
        default=0.03,
        env="AUDIO_SPEECH_PEAK_THRESHOLD",
    )
    AUDIO_SKIP_SILENT_CHUNKS: bool = Field(
        default=True,
        env="AUDIO_SKIP_SILENT_CHUNKS",
    )

    # VAD (Voice Activity Detection) para transcripción en tiempo real
    VAD_SILENCE_THRESHOLD_SEC: float = Field(
        default=0.9,
        env="VAD_SILENCE_THRESHOLD_SEC",
        description="Segundos de silencio para considerar fin de frase",
    )
    VAD_MIN_SPEECH_SEC: float = Field(
        default=0.3,
        env="VAD_MIN_SPEECH_SEC",
        description="Duración mínima de voz para considerar frase válida",
    )
    VAD_PRE_ROLL_SEC: float = Field(
        default=0.3,
        env="VAD_PRE_ROLL_SEC",
        description="Segundos de audio previo a conservar al detectar voz",
    )
    VAD_FRAME_DURATION_MS: int = Field(
        default=30,
        env="VAD_FRAME_DURATION_MS",
        description="Duración de cada frame de análisis VAD en ms",
    )
    VAD_NOISE_MULTIPLIER: float = Field(
        default=2.5,
        env="VAD_NOISE_MULTIPLIER",
        description="Multiplicador del ruido de fondo para decidir voz",
    )
    VAD_CONFIDENCE_THRESHOLD: float = Field(
        default=0.5,
        env="VAD_CONFIDENCE_THRESHOLD",
        description="Umbral de confianza Silero VAD (0.0-1.0). Menor = más sensible a voz",
    )
    VAD_MAX_UTTERANCE_SEC: float = Field(
        default=15.0,
        env="VAD_MAX_UTTERANCE_SEC",
        description="Máximo de segundos por frase antes de forzar transcripción",
    )
    WHISPER_INITIAL_PROMPT: str = Field(
        default="Conversación telefónica en español mexicano.",
        env="WHISPER_INITIAL_PROMPT",
        description="Prompt de contexto para mejorar la precisión de Whisper",
    )

    # Logging
    LOG_LEVEL: str = Field(default="INFO", env="LOG_LEVEL")
    LOG_FORMAT: str = "json"  # json o text

    # Seguridad
    ALLOWED_PHONE_PREFIXES: list = ["+34", "34", ""]  # España y local
    RATE_LIMIT_CALLS_PER_MINUTE: int = 100
    MAX_FAILED_AUTH_ATTEMPTS: int = 3

    class Config:
        """Configuración de Pydantic"""
        env_file = ".env"
        case_sensitive = True


# Instancia global de configuración
settings = Settings()


def get_settings() -> Settings:
    """
    Obtener la configuración global.
    Usable como dependencia en FastAPI.
    
    Returns:
        Settings: Objeto de configuración
    """
    return settings
