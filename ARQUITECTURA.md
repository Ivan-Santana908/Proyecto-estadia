# Arquitectura del Sistema IVR Inteligente

## 1. Visión General del Sistema

Un sistema IVR (Interactive Voice Response) inteligente que procesa llamadas telefónicas mediante inteligencia artificial, permitiendo interacciones naturales y automatización de procesos empresariales.

### Flujo de Operación Principal

```
Cliente Telefónico
    ↓
[PBX Asterisk/Grandstream]
    ↓
[AMI - Asterisk Manager Interface]
    ↓
[Servidor FastAPI - Núcleo Inteligente]
    ├─ Speech-to-Text (Whisper OpenAI)
    ├─ NLP - Interpretación de Intención
    ├─ Actions - Ejecución de Lógica
    ├─ APIs Externas (PMS Hotel, etc.)
    └─ Text-to-Speech (TTS)
    ↓
[Respuesta de Audio]
    ↓
Cliente Telefónico
```

## 2. Componentes del Sistema

### 2.1 Capa de Telecomunicaciones
- **AMI (Asterisk Manager Interface)**
  - Interfaz de gestión de Asterisk
  - Manejo de estados de llamadas
  - Ruteo dinámico
  - Grabación de audio

### 2.2 Capa de Procesamiento de Voz
- **Speech-to-Text (STT)**
  - Entrada: Audio (PCM, WAV, MP3)
  - Herramienta: OpenAI Whisper / Google Speech-to-Text
  - Salida: Texto transcrito

### 2.3 Capa de Procesamiento de Lenguaje Natural (NLP)
- **Intent Recognition**
  - Clasificación de intenciones del usuario
  - Extracción de entidades
  - Análisis de sentimiento (opcional)
  - Opciones:
    - Reglas simples (implementación base)
    - Transformers (BERT, DistilBERT)
    - OpenAI GPT API (más potente)

### 2.4 Capa de Acciones y Lógica de Negocio
- **Gestor de Acciones**
  - Mapeo intención → acción
  - Validación de parámetros
  - Ejecución de operaciones
  - Manejo de contexto

### 2.5 Capa de Integraciones Externas
- **API Gateway**
  - PMS Hotel (check-in, reservaciones)
  - Sistemas de Facturación
  - Bases de datos
  - Servicios de terceros

### 2.6 Capa de Generación de Voz
- **Text-to-Speech (TTS)**
  - Entrada: Texto de respuesta
  - Herramienta: Google TTS, Microsoft Azure, o gTTS
  - Salida: Audio (MP3/WAV)

## 3. Arquitectura Técnica Detallada

```
┌─────────────────────────────────────────────────────────────┐
│                    CLIENTE TELEFÓNICO                        │
└──────────────────────┬──────────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────────┐
│                   PBX ASTERISK                               │
│              (Conmutador Telefónico)                         │
└──────────────────────┬──────────────────────────────────────┘
                       │ (Eventos vía TCP)
                       │
┌──────────────────────▼──────────────────────────────────────┐
│                  AMI GATEWAY                                 │
│           (Eventos de Llamadas)                             │
│    Host: localhost:5038                                     │
│    User: admin                                              │
└──────────────────────┬──────────────────────────────────────┘
                       │ (JSON/REST)
┌──────────────────────▼──────────────────────────────────────┐
│          SERVIDOR FASTAPI (Puerto 8000)                     │
│                                                              │
│  ┌───────────────────────────────────────────────────────┐  │
│  │              API Routes (/api/v1/*)                  │  │
│  │  • POST /call/receive      - Recibir llamada         │  │
│  │  • POST /audio/process     - Procesar audio          │  │
│  │  • GET  /call/status/{id}  - Estado de llamada       │  │
│  │  • POST /action/execute    - Ejecutar acción         │  │
│  └───────────────────────────────────────────────────────┘  │
│                       ↓                                       │
│  ┌───────────────────────────────────────────────────────┐  │
│  │         Call Manager (Orquestador)                   │  │
│  │  • Mantiene estado de llamadas                        │  │
│  │  • Orquesta flujo de procesamiento                    │  │
│  │  • Manejo de excepciones                             │  │
│  └───────────────────────────────────────────────────────┘  │
│                       ↓                                       │
│  ┌────────┬──────────┬──────────┬──────────┬──────────────┐ │
│  │        │          │          │          │              │ │
│  ▼        ▼          ▼          ▼          ▼              ▼ │
│ ┌──────┐┌──────┐ ┌──────┐ ┌────────┐ ┌──────────┐ ┌──────┐ │
│ │ STT  ││ NLP  │ │Entity│ │Context │ │ Action  │ │ TTS  │ │
│ │Module││Engine│ │Extract│ │Manager│ │Executor │ │Module│ │
│ └──────┘└──────┘ └──────┘ └────────┘ └──────────┘ └──────┘ │
│                       ↓                                       │
│  ┌───────────────────────────────────────────────────────┐  │
│  │      API Client Gateway (Integraciones)              │  │
│  │  • PMS Hotel                                         │  │
│  │  • CRM                                               │  │
│  │  • Facturación                                       │  │
│  │  • Bases de datos                                    │  │
│  └───────────────────────────────────────────────────────┘  │
└──────────────────────┬──────────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────────┐
│              SISTEMAS EXTERNOS                               │
│  • APIs de Terceros (Google, OpenAI, etc.)                 │
│  • Bases de Datos                                           │
│  • Servicios Cloud                                          │
└─────────────────────────────────────────────────────────────┘
```

## 4. Stack Tecnológico Recomendado

### Backend
- **Framework**: FastAPI (async, rápido, autodocumentado)
- **Python**: 3.9+
- **Async**: asyncio + aiohttp para llamadas concurrentes

### NLP & IA
- **STT**: OpenAI Whisper (alternativa: Google Speech-to-Text)
- **Intent Recognition**: spacy + reglas (inicial) o Hugging Face Transformers
- **Context Management**: En memoria o Redis
- **TTS**: gTTS (Google) / Microsoft Azure (alternativa: Elevenlabs)

### Telecomunicaciones
- **AMI Client**: py-asterisk o cliente custom vía socket
- **Audio**: librosa, scipy, pydub para procesamiento

### Base de Datos
- **Sesiones**: PostgreSQL (base de datos principal)
- **Cache**: Redis (contexto, estado de llamadas)
- **Logs**: Elasticsearch + Kibana (opcional)

### DevOps
- **Containerización**: Docker + Docker Compose
- **Orquestación**: Kubernetes (producción)
- **Monitoring**: Prometheus + Grafana
- **Logs**: ELK Stack o Datadog

## 5. Flujo Detallado de una Llamada

```
1. SETUP INICIAL
   ├─ PBX Asterisk recibe llamada
   ├─ AMI notifica al servidor
   └─ Se crea sesión de CallSession

2. RECEPCIÓN DE AUDIO
   ├─ Usuario habla
   ├─ Asterisk graba audio en archivo
   └─ Archivo se envía al servidor (callback)

3. CONVERSIÓN STT
   ├─ Input: Audio (wav/mp3)
   ├─ Whisper procesa
   └─ Output: Texto + confianza

4. ANÁLISIS NLP
   ├─ Extracción de intención
   ├─ Extracción de entidades
   └─ Consulta de contexto

5. EJECUCIÓN DE ACCIÓN
   ├─ Validación de parámetros
   ├─ Llamada a API externa
   ├─ Actualización de contexto
   └─ Generación de respuesta

6. GENERACIÓN TTS
   ├─ Input: Texto de respuesta
   ├─ TTS genera audio
   └─ Output: Audio (mp3)

7. REPRODUCCIÓN
   ├─ Audio se envía a Asterisk
   ├─ Se reproduce al usuario
   └─ Se espera siguiente entrada

8. CIERRE
   ├─ Número máximo de turnos alcanzado O
   ├─ Usuario solicita desconectar
   └─ Sesión se archiva
```

## 6. Estructura de Datos Clave

### CallSession
```python
{
    "call_id": "string (UUID)",
    "caller_id": "string (número telefónico)",
    "start_time": "datetime",
    "intent_history": [{
        "intent": "string",
        "confidence": "float",
        "timestamp": "datetime"
    }],
    "context": {
        "user_name": "string",
        "guest_id": "string",
        "reservation_id": "string",
        "turn_count": "int"
    },
    "status": "enum (ACTIVE, WAITING, CLOSED, ERROR)"
}
```

### IntentResult
```python
{
    "intent": "string",
    "confidence": "float",
    "entities": {
        "room_number": "string",
        "date": "date",
        "service": "string"
    },
    "raw_text": "string",
    "language": "string"
}
```

## 7. Manejo de Errores

### Estrategias
1. **Fallback a Text-to-Speech**: Si AMI falla, usar TTS para notificar
2. **Reintentos Exponenciales**: Para APIs externas
3. **Circuit Breaker**: Desconectar servicios no disponibles
4. **Logging Detallado**: Auditoría completa de llamadas
5. **Timeout Handlers**: Máximo 30 segundos por etapa

## 8. Escalabilidad

### Horizontalmente
- Múltiples instancias de FastAPI
- Load Balancer (Nginx)
- Redis para compartir contexto

### Verticalmente
- Async/await para máxima concurrencia
- Connection pools para bases de datos
- Caché de modelos NLP en memoria

## 9. Seguridad

- **Autenticación AMI**: Usuario/Contraseña
- **Validación de entrada**: Pydantic models
- **Rate Limiting**: Por número telefónico
- **Encriptación**: TLS para comunicaciones
- **GDPR**: Anonimización de datos de llamadas
- **PII**: No almacenar números de tarjeta, etc.

## 10. Fases de Implementación

### Fase 1: MVP (Actual)
- ✅ Estructura modular
- ✅ API con endpoints
- ✅ NLP simulado (reglas)
- ✅ Integraciones mock
- ✅ TTS mock

### Fase 2: Integración Real
- 🔲 Whisper real
- 🔲 AMI real
- 🔲 APIs reales del PMS
- 🔲 Streaming de audio

### Fase 3: Producción
- 🔲 Escalabilidad (Kubernetes)
- 🔲 Monitoring (Prometheus)
- 🔲 ML avanzado (GPT-4)
- 🔲 Multi-idioma
