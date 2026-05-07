# Guía de Integración: De Mock a Producción

## Cambiar Providers de Mock a Real

Este documento explica cómo integrar componentes reales cuando estés listo para producción.

---

## 1. Speech-to-Text (STT)

### Actual: MockSTTProvider ✅
```ini
# .env
STT_PROVIDER=mock
```

Usa respuestas simuladas. Perfecto para desarrollo.

### Pasar a: OpenAI Whisper

#### Paso 1: Instalar Whisper
```bash
pip install openai-whisper
pip install librosa scipy pydub

# Descargar modelo (la primera vez)
python -c "import whisper; whisper.load_model('base')"
```

#### Paso 2: Actualizar .env
```ini
STT_PROVIDER=whisper
WHISPER_MODEL=base    # tiny, base, small, medium, large
```

#### Paso 3: Código actualizado (en `orchestrator.py`)
```python
# Cambiar la inicialización
self.stt_provider = get_stt_provider(settings.STT_PROVIDER)
# Ya funciona automáticamente con el factory pattern
```

#### Paso 4: Usar en producción
```python
from ivr_system.modules.speech_to_text import WhisperSTTProvider

# Usar directamente
stt = WhisperSTTProvider(model_name="small", device="cuda")
result = await stt.transcribe(stt_request)
```

---

## 2. Text-to-Speech (TTS)

### Actual: MockTTSProvider ✅
```ini
# .env
TTS_PROVIDER=mock
```

Simula generación de audio.

### Pasar a: Google Cloud TTS

#### Paso 1: Configurar Google Cloud
```bash
# 1. Ir a https://console.cloud.google.com
# 2. Crear proyecto
# 3. Habilitar "Text-to-Speech API"
# 4. Crear Service Account con credenciales JSON
# 5. Descargar JSON a archivo local
```

#### Paso 2: Instalar cliente
```bash
pip install google-cloud-texttospeech
```

#### Paso 3: Actualizar .env
```ini
TTS_PROVIDER=google
GOOGLE_CLOUD_PROJECT=tu-proyecto-id
GOOGLE_APPLICATION_CREDENTIALS=/ruta/a/credentials.json
```

#### Paso 4: Usar
```python
from ivr_system.modules.text_to_speech import GoogleTTSProvider

tts = GoogleTTSProvider(project_id="tu-proyecto")
result = await tts.synthesize(tts_request)
```

### Alternativa: Microsoft Azure TTS

```bash
# Instalar
pip install azure-cognitiveservices-speech

# Configurar .env
TTS_PROVIDER=azure
AZURE_SPEECH_KEY=tu-clave
AZURE_SPEECH_REGION=westeurope
```

---

## 3. NLP (Intent Recognition)

### Actual: RuleBasedNLPEngine ✅
```python
# Basado en reglas y palabras clave
```

Simple pero efectivo para casos básicos.

### Pasar a: Transformers (Modelos de IA)

#### Opción A: spaCy NER + Clasificación custom
```bash
pip install spacy
python -m spacy download es_core_news_sm
```

```python
# engine.py
import spacy

class SpacyNLPEngine(NLPEngine):
    def __init__(self):
        self.nlp = spacy.load("es_core_news_sm")
        
    async def process_text(self, text: str) -> IntentResult:
        doc = self.nlp(text)
        # Extraer entidades
        entities = [ent.text for ent in doc.ents]
        # Clasificar intención
        ...
```

#### Opción B: Hugging Face Transformers (Más potente)
```bash
pip install transformers torch
```

```python
from transformers import pipeline

# Clasificador preentrenado
classifier = pipeline("zero-shot-classification", 
                     model="joeddav/xlm-roberta-large-xnli")

def classify_intent(text):
    intents = ["check_in", "check_out", "room_service", ...]
    result = classifier(text, intents)
    return result["labels"][0], result["scores"][0]
```

#### Opción C: GPT-4 API (Más avanzado)
```bash
pip install openai
```

```python
import openai

async def classify_with_gpt(text: str):
    response = await openai.ChatCompletion.acreate(
        model="gpt-4",
        messages=[{
            "role": "user",
            "content": f"Classify this: {text}\nIntents: check_in, check_out, ..."
        }]
    )
    return response.choices[0].message.content
```

---

## 4. Telefonía (AMI - Asterisk Manager Interface)

### Actual: MockAMIClient ✅
```ini
# .env
AMI_ENABLED=false
```

Simula todas las operaciones.

### Pasar a: Asterisk Real

#### Paso 1: Instalar Asterisk
```bash
# Ubuntu/Debian
sudo apt install asterisk

# CentOS/RHEL
sudo yum install asterisk

# macOS (con Homebrew)
brew install asterisk

# O usar Docker (RECOMENDADO)
docker run -d \
  -p 5038:5038 \
  -p 5060:5060/udp \
  -e AMI_USER=admin \
  -e AMI_PASSWORD=admin123 \
  asterisk:latest
```

#### Paso 2: Configurar AMI
Editar `/etc/asterisk/manager.conf`:
```ini
[general]
enabled = yes
port = 5038
bindaddr = 0.0.0.0

[admin]
secret = admin123
permit = 0.0.0.0/0.0.0.0
read = all
write = all
```

Reiniciar Asterisk:
```bash
sudo systemctl restart asterisk
# O en Docker
docker restart asterisk
```

#### Paso 3: Instalar librería Python
```bash
pip install asterisk-ami
# O
pip install py-ami
```

#### Paso 4: Actualizar .env
```ini
AMI_ENABLED=true
AMI_HOST=localhost      # O IP del servidor
AMI_PORT=5038
AMI_USER=admin
AMI_PASSWORD=admin123
```

#### Paso 5: Implementar RealAMIClient
```python
# modules/telephony/__init__.py

class RealAMIClient(AMIClient):
    async def connect(self) -> bool:
        try:
            import asterisk.ami
            
            self.connection = asterisk.ami.AMIClient(
                self.host, self.port
            )
            self.connection.login(self.user, self.password)
            logger.info("Conectado a Asterisk AMI")
            return True
        except Exception as e:
            logger.error(f"Error conectando AMI: {e}")
            return False

    async def send_command(self, command: str, **kwargs):
        # Implementar usando py-asterisk
        # ...
```

#### Paso 6: Testear conexión
```bash
# Usar telnet
telnet localhost 5038

# Output esperado:
# Asterisk Call Manager/11.0.0
# Response: Success
# Message: Authentication accepted
```

---

## 5. Base de Datos (PostgreSQL)

### Actual: En Memoria ✅
```python
# core/orchestrator.py
self.active_sessions: Dict[str, CallSession] = {}
```

Sesiones se pierden al reiniciar.

### Pasar a: PostgreSQL

#### Paso 1: Instalar PostgreSQL
```bash
# Ubuntu/Debian
sudo apt install postgresql postgresql-contrib

# macOS (Homebrew)
brew install postgresql

# O Docker
docker run -d \
  -e POSTGRES_PASSWORD=password \
  -p 5432:5432 \
  postgres:15
```

#### Paso 2: Crear base de datos
```bash
# Conectar a PostgreSQL
psql -U postgres

# Crear BD
CREATE DATABASE ivr_system;
CREATE USER ivr_user WITH PASSWORD 'secure_password';
GRANT ALL PRIVILEGES ON DATABASE ivr_system TO ivr_user;
```

#### Paso 3: Instalar SQLAlchemy
```bash
pip install sqlalchemy psycopg2-binary
```

#### Paso 4: Crear modelos
```python
# models/database.py
from sqlalchemy import create_engine, Column, String, DateTime, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

DATABASE_URL = "postgresql://ivr_user:password@localhost/ivr_system"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

class CallSessionDB(Base):
    __tablename__ = "call_sessions"
    
    call_id = Column(String, primary_key=True)
    caller_id = Column(String)
    status = Column(String)
    start_time = Column(DateTime)
    end_time = Column(DateTime)
    context = Column(JSON)
    intent_history = Column(JSON)
```

#### Paso 5: Actualizar Orchestrator
```python
class CallOrchestrator:
    def __init__(self):
        # ...
        self.db = SessionLocal()
    
    async def receive_call(self, request: CallReceiveRequest):
        session = CallSession(...)
        
        # Guardar en BD
        db_session = CallSessionDB(
            call_id=session.call_id,
            # ...
        )
        self.db.add(db_session)
        self.db.commit()
```

---

## 6. Caching (Redis)

### Actual: No implementado
```ini
REDIS_ENABLED=false
```

### Pasar a: Redis

#### Instalación
```bash
# Ubuntu/Debian
sudo apt install redis-server

# macOS (Homebrew)
brew install redis

# Docker
docker run -d -p 6379:6379 redis:latest
```

#### Código
```bash
pip install redis aioredis
```

```python
# services/cache.py
import aioredis

class CacheService:
    def __init__(self, redis_url: str):
        self.redis = None
        self.url = redis_url
    
    async def connect(self):
        self.redis = await aioredis.create_redis_pool(self.url)
    
    async def get_session(self, call_id: str):
        data = await self.redis.get(f"session:{call_id}")
        return json.loads(data) if data else None
    
    async def set_session(self, call_id: str, session: dict):
        await self.redis.setex(
            f"session:{call_id}", 
            3600,  # 1 hora TTL
            json.dumps(session)
        )
```

---

## 7. Escala a Múltiples Instancias

### Arquitectura
```
Load Balancer (Nginx)
    ↓
[IVR Instance 1] [IVR Instance 2] [IVR Instance 3]
    ↓               ↓                ↓
    └─── PostgreSQL (compartida)
    └─── Redis (compartida)
    └─── Asterisk AMI (centralizado)
```

### Configuración con Docker Compose
```yaml
version: '3.8'

services:
  postgres:
    image: postgres:15
    environment:
      POSTGRES_PASSWORD: secure_password
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:latest
    ports:
      - "6379:6379"

  ivr1:
    build: .
    ports:
      - "8001:8000"
    environment:
      DATABASE_URL: postgresql://...
      REDIS_URL: redis://redis:6379
    depends_on:
      - postgres
      - redis

  ivr2:
    build: .
    ports:
      - "8002:8000"
    environment:
      DATABASE_URL: postgresql://...
      REDIS_URL: redis://redis:6379
    depends_on:
      - postgres
      - redis

  nginx:
    image: nginx:latest
    ports:
      - "80:80"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
    depends_on:
      - ivr1
      - ivr2
```

---

## Checklist de Migración a Producción

### Fase 1: Desarrollo (Donde estás ahora)
- [x] Mock STT
- [x] Mock TTS
- [x] Mock NLP
- [x] Mock AMI
- [x] En memoria (sin BD)

### Fase 2: Pruebas
- [ ] Instalar Whisper
- [ ] Activar Google TTS
- [ ] Configurar PostgreSQL
- [ ] Probar con datos reales
- [ ] Testing end-to-end

### Fase 3: Staging
- [ ] Instalar Asterisk
- [ ] Configurar AMI
- [ ] Activar Redis
- [ ] Logging avanzado
- [ ] Monitoring

### Fase 4: Producción
- [ ] Load Balancer
- [ ] Múltiples instancias
- [ ] SSL/TLS
- [ ] Backups automáticos
- [ ] Disaster Recovery
- [ ] Monitoring 24/7

---

## Métricas de Rendimiento

```python
# Agregar a orchestrator.py
from time import time

class MetricsCollector:
    async def measure_stt(self, request):
        start = time()
        result = await self.stt_provider.transcribe(request)
        duration = time() - start
        
        logger.info(f"STT: {duration*1000:.0f}ms", extra={
            "metric": "stt_duration",
            "duration_ms": duration * 1000,
            "confidence": result.confidence
        })
        return result
```

---

## Problemas Comunes

| Problema | Causa | Solución |
|----------|-------|----------|
| Whisper muy lento | Modelo grande | Usar `tiny` o `base` |
| Errores de conexión AMI | Firewall | Permitir puerto 5038 |
| PostgreSQL "too many connections" | Conexiones no cerradas | Implementar connection pooling |
| Redis error "ECONNREFUSED" | Redis no corriendo | `docker run redis` o `sudo service redis-server start` |
| Timeouts de API | Server sobrecargado | Agregar más instancias con load balancer |

---

## Próximos Pasos

1. **Lee la documentación oficial:**
   - Whisper: https://github.com/openai/whisper
   - Asterisk: https://www.asterisk.org/
   - PostgreSQL: https://www.postgresql.org/docs/
   - Redis: https://redis.io/docs/

2. **Implementa gradualmente:**
   - Primero STT real
   - Luego BD
   - Luego AMI
   - Finalmente escala

3. **Testing:**
   - Unit tests para cada módulo
   - Integration tests
   - Load testing
   - Stress testing

---

¡**Estás preparado para llevar el sistema a producción!** 🚀
