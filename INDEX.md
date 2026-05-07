# 📑 Índice del Proyecto - Sistema IVR Inteligente

## 📚 Documentación Principal

### Para Empezar Rápido
1. **[QUICKSTART.md](QUICKSTART.md)** ⭐ **EMPIEZA AQUÍ**
   - 5 minutos para que funcione
   - Pasos de instalación simplificados
   - Primeros comandos
   - Troubleshooting rápido

2. **[README.md](README.md)**
   - Documentación completa
   - Descripción de features
   - Estructura de carpetas
   - API endpoints detallados
   - Ejemplos de uso
   - Instalación de Asterisk

3. **[ARQUITECTURA.md](ARQUITECTURA.md)**
   - Diseño completo del sistema
   - Diagramas de flujo
   - Componentes detallados
   - Stack tecnológico
   - Fases de implementación

4. **[INTEGRATION_GUIDE.md](INTEGRATION_GUIDE.md)**
   - De Mock a componentes reales
   - Integración Whisper
   - Integración Google/Azure TTS
   - Integración Asterisk AMI
   - Escalabilidad a producción

---

## 🐍 Código del Sistema

### Core (Núcleo del Sistema)
```
ivr_system/
├── main.py                 ← FastAPI application (punto de entrada)
├── config.py              ← Configuración centralizada
└── core/
    └── orchestrator.py    ← ⭐ ORQUESTADOR CENTRAL (coordina todo)
```

### Módulos de Procesamiento
```
ivr_system/modules/
├── speech_to_text/        ← STT (Audio → Texto)
│   └── __init__.py       
│       - MockSTTProvider (simulado)
│       - WhisperSTTProvider (futuro)
│       - GoogleSTTProvider (futuro)
│
├── nlp/                   ← NLP (Intent Recognition)
│   └── __init__.py
│       - RuleBasedNLPEngine (reglas, actual)
│       - SpacyNLPEngine (futuro)
│
├── actions/               ← Ejecución de acciones
│   └── __init__.py
│       - CheckInAction
│       - CheckOutAction
│       - RoomServiceAction
│       - ReceptionAction
│       - ComplaintAction
│       - InquiryAction
│       - UnknownAction
│
├── text_to_speech/        ← TTS (Texto → Audio)
│   └── __init__.py
│       - MockTTSProvider (simulado)
│       - GoogleTTSProvider (futuro)
│       - AzureTTSProvider (futuro)
│
└── telephony/             ← Telefonía (AMI Asterisk)
    └── __init__.py
        - MockAMIClient (simulado)
        - RealAMIClient (futuro)
        - CallManager (gestor de llamadas)
```

### API REST
```
ivr_system/api/
└── routes.py              ← Endpoints FastAPI
    - POST   /call/receive
    - GET    /call/process-input
    - GET    /call/status/{call_id}
    - POST   /call/end
    - GET    /calls/active
    - GET    /health
    - POST   /diagnostic/test-stt
    - POST   /diagnostic/test-nlp
    - POST   /diagnostic/test-tts
```

### Modelos de Datos
```
ivr_system/models/
└── schemas.py             ← Pydantic models (validación)
    - STTRequest/Response
    - TTSRequest/Response
    - IntentResult
    - CallSession
    - ActionRequest/Response
    - HealthCheckResponse
```

---

## 🚀 Scripts Ejecutables

### Scripts de Inicio
```
├── demo.py                ← 🎮 Demostración interactiva (RECOMENDADO)
│                            Menú interactivo para probar el sistema
│
├── check_installation.py  ← ✅ Verificación de instalación
│                            Valida que todo está instalado correctamente
│
└── ivr_system/main.py     ← Ejecutable como servidor FastAPI
                            python -m uvicorn ivr_system.main:app --reload
```

### Cómo Ejecutar
```bash
# Opción 1: Demostración interactiva (MEJOR PARA EMPEZAR)
python demo.py

# Opción 2: Servidor FastAPI con hot-reload
python -m uvicorn ivr_system.main:app --reload

# Opción 3: Servidor sin reload (producción)
python -m uvicorn ivr_system.main:app --host 0.0.0.0 --port 8000

# Opción 4: Verificar instalación
python check_installation.py
```

---

## ⚙️ Configuración

```
├── .env.example           ← Variables de entorno (ejemplo)
├── .env                   ← Variables de entorno (local, crear desde .env.example)
└── ivr_system/config.py   ← Configuración en Python (lee .env)

Principales variables .env:
  STT_PROVIDER=mock        (o whisper, google)
  TTS_PROVIDER=mock        (o google, azure)
  AMI_ENABLED=false        (o true para Asterisk real)
  API_PORT=8000
  DEBUG=true
```

---

## 📦 Dependencias

```
requirements.txt          ← Todas las dependencias Python

Principales:
- fastapi              (framework web)
- uvicorn              (servidor ASGI)
- pydantic             (validación de datos)
- aiohttp              (HTTP async)
- spacy                (NLP)
- google-cloud-*       (Google services)
- postgresql/redis     (bases de datos)
```

---

## 🧪 Testing

### Scripts de Prueba
```bash
# Test directo
python check_installation.py

# Demo interactiva
python demo.py

# API con cURL (requiere servidor corriendo)
curl http://localhost:8000/health

# Python
import requests
requests.get("http://localhost:8000/api/v1/health")

# JavaScript/Fetch
fetch("http://localhost:8000/api/v1/health")
```

### Endpoints para Testing
```
GET  /health                              → Health check
POST /api/v1/call/receive                 → Recibir llamada
GET  /api/v1/call/process-input?...       → Procesar entrada
GET  /api/v1/call/status/{call_id}        → Estado
POST /api/v1/diagnostic/test-stt          → Test STT
POST /api/v1/diagnostic/test-nlp          → Test NLP
POST /api/v1/diagnostic/test-tts          → Test TTS
```

---

## 🔄 Flujo de Datos

```
Usuario Telefónico
    ↓
[Recepción de llamada]  ← POST /call/receive
    ↓
[Audio/Texto del usuario]
    ↓
[STT Module]            ← Convierte audio a texto
    ↓
[NLP Module]            ← Detecta intención y entidades
    ↓
[Action Executor]       ← Ejecuta acción específica
    ↓
[External APIs]         ← Llama APIs del PMS, BD, etc.
    ↓
[TTS Module]            ← Convierte respuesta a audio
    ↓
[Response to User]      ← Se reproduce en el teléfono
```

---

## 📊 Estructura de Clases Principales

### CallOrchestrator (Orquestador Central)
```python
class CallOrchestrator:
    stt_provider        # Speech-to-Text
    nlp_engine          # NLP/Intent Recognition
    tts_provider        # Text-to-Speech
    ami_client          # Comunicación con Asterisk
    call_manager        # Gestor de llamadas
    active_sessions     # Sesiones activas
    
    async def receive_call()        # Recibir nueva llamada
    async def process_user_input()  # Procesar entrada
    async def end_call()            # Finalizar llamada
```

### Flujo de procesamiento típico
```python
1. receive_call()          → Crea CallSession
2. process_user_input()    → Ejecuta pipeline:
   a. STT: audio → texto
   b. NLP: detecta intención
   c. Action: ejecuta acción
   d. TTS: genera respuesta
3. end_call()              → Cierra sesión
```

---

## 🎯 Casos de Uso Implementados

```
1. Check-In                 → Recepción de huésped
2. Check-Out               → Salida de huésped
3. Room Service            → Servicio a habitación
4. Reception               → Conexión con recepción
5. Complaint               → Registro de quejas
6. Inquiry                 → Responder preguntas
7. Unknown                 → Manejo de intenciones desconocidas
```

---

## 📈 Roadmap de Implementación

### ✅ Fase 1: MVP (Completado)
- Estructura modular
- Simulaciones (Mock)
- API REST
- Orquestador central

### 🔄 Fase 2: Integraciones Reales
- [ ] Whisper STT real
- [ ] Google/Azure TTS real
- [ ] Asterisk AMI real
- [ ] PostgreSQL DB
- [ ] Redis Cache

### 🚀 Fase 3: Producción
- [ ] Escalabilidad
- [ ] Load Balancer
- [ ] Monitoring
- [ ] Multi-idioma
- [ ] GPT-4 Integration

---

## 🔗 Relaciones entre Archivos

```
main.py (punto de entrada)
  ↓
config.py (configuración)
  ↓
core/orchestrator.py (orquestador)
  ├─→ modules/speech_to_text/__init__.py
  ├─→ modules/nlp/__init__.py
  ├─→ modules/actions/__init__.py
  ├─→ modules/text_to_speech/__init__.py
  ├─→ modules/telephony/__init__.py
  ├─→ models/schemas.py (validación)
  └─→ api/routes.py (endpoints)
      └─→ orchestrator (inyectado como dependencia)
```

---

## 🛠️ Cómo Modificar el Sistema

### Agregar Nueva Intención
1. Añadir enum en `models/schemas.py`
2. Crear ActionExecutor en `modules/actions/__init__.py`
3. Agregar palabras clave en `modules/nlp/__init__.py`
4. Registrar en factory en `modules/actions/__init__.py`

### Cambiar Provider de STT
```python
# En .env
STT_PROVIDER=whisper  # o google, azure

# El sistema se adapta automáticamente via factory pattern
```

### Agregar Nueva API Externa
1. Crear método en ActionExecutor apropiado
2. Implementar `_call_*_api()` con requests real
3. Manejar errores y timeouts

---

## 📱 URLs Importantes

### Local Development
- **API Main:** http://localhost:8000
- **Swagger Docs:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc
- **Health Check:** http://localhost:8000/health

### Producción (cuando esté lista)
- **API:** https://your-domain.com
- **Health:** https://your-domain.com/health

---

## 🎓 Cómo Aprender el Sistema

### Día 1: Entender la Arquitectura
1. Lee ARQUITECTURA.md (30 min)
2. Mira QUICKSTART.md (5 min)
3. Ejecuta `python demo.py` (15 min)

### Día 2: Explorar el Código
1. Abre `ivr_system/core/orchestrator.py` (20 min)
2. Lee `ivr_system/modules/` (30 min)
3. Prueba endpoints en `/docs` (20 min)

### Día 3: Personalizar
1. Modifica intenciones en `modules/nlp/__init__.py`
2. Agrega una nueva acción en `modules/actions/__init__.py`
3. Prueba en `python demo.py`

### Día 4: Integrar
1. Sigue INTEGRATION_GUIDE.md
2. Integra Whisper o Google STT
3. Conecta a tu PMS real

---

## 💡 Tips & Tricks

### Debugging
```python
# Agregar logging en orchestrator.py
logger.info(f"DEBUG: {variable}")

# O usar print simple
print(f"DEBUG: {result}")
```

### Performance
```bash
# Monitorear uso de memoria
python -m memory_profiler ivr_system/main.py

# Profiling
python -m cProfile -s cumtime ivr_system/main.py
```

### Testing
```bash
# Test individual
pytest tests/test_npl.py -v

# Test con coverage
pytest --cov=ivr_system
```

---

## 🚨 Troubleshooting Rápido

| Error | Solución |
|-------|----------|
| `No module named` | `pip install -r requirements.txt` |
| `Port already in use` | Cambiar `API_PORT` en `.env` |
| `AMI connection error` | Verificar `AMI_ENABLED=false` si no tienes Asterisk |
| `Slow STT` | Usar modelo `tiny` en lugar de `large` |
| `Out of memory` | Ejecutar instancias separadas |

---

## 📞 Contacto & Soporte

**Documentación Online:**
- FastAPI: https://fastapi.tiangolo.com/
- Pydantic: https://docs.pydantic.dev/
- Asterisk: https://www.asterisk.org/
- Whisper: https://github.com/openai/whisper

---

## 📝 Checklist para Ir a Producción

- [ ] Leí ARQUITECTURA.md
- [ ] Ejecuté `python demo.py`
- [ ] Probé todos los endpoints
- [ ] Cambié variables de .env
- [ ] Instalé dependencias adicionales
- [ ] Configuré Asterisk/Whisper
- [ ] Creé base de datos
- [ ] Configuré Redis
- [ ] Probé con datos reales
- [ ] Setup monitoring
- [ ] Configuré backups
- [ ] Deploy en servidor

---

**¡El proyecto está listo para comenzar!** 🚀

**Próximo paso:** Ejecuta `python demo.py`
