# Sistema IVR Inteligente 🤖📞

**Sistema de Contestadora Automática Inteligente (IVR) con Inteligencia Artificial, Procesamiento de Lenguaje Natural y Telecomunicaciones**

---

## 📋 Tabla de Contenidos

1. [Descripción del Proyecto](#descripción-del-proyecto)
2. [Requisitos Previos](#requisitos-previos)
3. [Instalación](#instalación)
4. [Estructura del Proyecto](#estructura-del-proyecto)
5. [Configuración](#configuración)
6. [Ejecución](#ejecución)
7. [API Endpoints](#api-endpoints)
8. [Testing y Ejemplos](#testing-y-ejemplos)
9. [Integración con Asterisk](#integración-con-asterisk)
10. [Roadmap](#roadmap)

---

## Descripción del Proyecto

### Objetivo
Crear un **IVR (Interactive Voice Response) inteligente** que:
- Recibe llamadas telefónicas
- Convierte voz a texto (STT)
- Interpreta intención del usuario (NLP)
- Ejecuta acciones (APIs externas, PMS)
- Controla flujo telefónico (Asterisk/AMI)
- Genera respuestas inteligentes (TTS)

### Características Principales
✅ **Modular y escalable**
✅ **Stack moderno (FastAPI, Python 3.9+)**
✅ **Completamente tipado (Type hints)**
✅ **Fácil integración (simulaciones incluidas)**
✅ **Ready para producción (estructura profesional)**
✅ **Preparado para IA avanzada (Whisper, GPT, etc.)**

---

## Requisitos Previos

### Sistema Operativo
- **Windows 10/11** o **Linux/macOS**
- Terminal/PowerShell/Bash

### Software Requerido
- **Python 3.9+** → [Descargar](https://www.python.org/)
- **Git** → [Descargar](https://git-scm.com/)
- **Visual Studio Code** (recomendado) → [Descargar](https://code.visualstudio.com/)

### Verificar Instalación
```bash
python --version
pip --version
```

---

## Instalación

### Paso 1: Clonar/Descargar el Proyecto

```bash
# Si ya está descargado, navega a la carpeta
cd "c:\Users\cod_z\Documents\Proyecto estadia"

# O si quieres clonar un repositorio
git clone <repository-url>
cd proyecto-estadia
```

### Paso 2: Crear Entorno Virtual

#### En Windows (PowerShell/CMD):
```powershell
# Crear entorno virtual
python -m venv venv

# Activar entorno virtual
.\venv\Scripts\Activate

# Deberías ver (venv) en tu terminal
```

#### En Linux/macOS:
```bash
python3 -m venv venv
source venv/bin/activate
```

### Paso 3: Instalar Dependencias

```bash
# Actualizar pip (importante)
pip install --upgrade pip

# Instalar dependencias del proyecto
pip install -r requirements.txt
```

**Nota:** Este paso puede tomar 2-5 minutos.

### Paso 4: Configurar Variables de Entorno

```bash
# Copiar archivo de ejemplo
cp .env.example .env

# O en Windows
copy .env.example .env

# Editar .env con tus valores (opcional para desarrollo)
# En Windows: notepad .env
# En Linux: nano .env
```

---

## Estructura del Proyecto

```
Proyecto estadia/
├── ARQUITECTURA.md                 # Documentación de arquitectura
├── requirements.txt                # Dependencias Python
├── .env.example                    # Variables de entorno ejemplo
│
├── ivr_system/                     # Paquete principal
│   ├── __init__.py                 # Inicializador
│   ├── main.py                     # Aplicación FastAPI
│   ├── config.py                   # Configuración centralizada
│   │
│   ├── models/
│   │   ├── schemas.py              # Modelos Pydantic (validación)
│   │   └── __init__.py
│   │
│   ├── core/
│   │   ├── orchestrator.py         # Orquestador principal ⭐
│   │   └── __init__.py
│   │
│   ├── modules/                    # Módulos de procesamiento
│   │   ├── speech_to_text/         # STT (Whisper, Google)
│   │   │   └── __init__.py
│   │   ├── nlp/                    # NLP (Intent, Entities)
│   │   │   └── __init__.py
│   │   ├── actions/                # Ejecución de acciones
│   │   │   └── __init__.py
│   │   ├── text_to_speech/         # TTS (Síntesis de voz)
│   │   │   └── __init__.py
│   │   └── telephony/              # Telefonía (AMI, Asterisk)
│   │       └── __init__.py
│   │
│   ├── api/
│   │   ├── routes.py               # Endpoints REST
│   │   └── __init__.py
│   │
│   ├── integrations/               # Integraciones externas
│   ├── services/                   # Servicios de negocio
│   ├── utils/                      # Funciones auxiliares
│   └── utils/
│
└── tests/                          # Tests unitarios
    └── (próximamente)
```

### Diagrama de Flujo

```
Cliente Telefónico
    ↓
[Recepción de Llamada]
    ↓
[STT: Audio → Texto]
    ↓
[NLP: Intención + Entidades]
    ↓
[Actions: Ejecutar Lógica]
    ↓
[APIs: PMS, Bases de datos]
    ↓
[TTS: Texto → Audio]
    ↓
[Respuesta al Usuario]
```

---

## Configuración

### Archivo .env

Editar `.ivr_system/.env` para cambiar configuraciones:

```ini
# Desarrollo
ENVIRONMENT=development
DEBUG=true

# STT (Speech-to-Text)
STT_PROVIDER=mock      # Opciones: mock, whisper, google

# TTS (Text-to-Speech)
TTS_PROVIDER=mock      # Opciones: mock, google, azure

# AMI (Asterisk) - Cambiar a true si tienes servidor
AMI_ENABLED=false
```

### Cambiar Provider de STT

#### Opción 1: Mock (Recomendado para inicio)
```ini
STT_PROVIDER=mock
```

#### Opción 2: OpenAI Whisper
```bash
pip install openai-whisper
```
```ini
STT_PROVIDER=whisper
```

#### Opción 3: Google Speech-to-Text
```bash
pip install google-cloud-speech
```
```ini
STT_PROVIDER=google
GOOGLE_CLOUD_PROJECT=your-project-id
GOOGLE_APPLICATION_CREDENTIALS=/path/to/credentials.json
```

---

## Ejecución

### Opción 1: Ejecutar Directamente

```bash
# Asegúrate de estar en el directorio correcto
cd ivr_system

# Ejecutar la aplicación
python main.py
```

**Resultado esperado:**
```
==============================
Iniciando IVR Sistema Inteligente v1.0.0
==============================
Entorno: development
Debug: true
STT Provider: mock
TTS Provider: mock
AMI Enabled: false
==============================
Sistema listo en http://0.0.0.0:8000
API docs disponible en http://0.0.0.0:8000/docs
==============================
```

### Opción 2: Ejecutar con Uvicorn (Recomendado)

```bash
# Desde la raíz del proyecto
uvicorn ivr_system.main:app --reload --host 0.0.0.0 --port 8000
```

### Opción 3: Ejecutar en VS Code

1. Abrir archivo `ivr_system/main.py`
2. Presionar `F5` o `Ctrl+Shift+D`
3. Seleccionar "Python" como depurador

---

## API Endpoints

### 🟢 Health Check
```bash
GET http://localhost:8000/health
```

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00.000Z",
  "services": {
    "orchestrator": true,
    "stt_provider": true,
    "nlp_engine": true,
    "tts_provider": true
  },
  "version": "1.0.0"
}
```

### 📞 1. Recibir Llamada
```bash
POST http://localhost:8000/api/v1/call/receive
Content-Type: application/json

{
  "caller_id": "+34612345678"
}
```

**Response:**
```json
{
  "call_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "active",
  "message": "Llamada registrada exitosamente"
}
```

### 🎙️ 2. Procesar Entrada de Usuario
```bash
GET http://localhost:8000/api/v1/call/process-input?call_id=550e8400-e29b-41d4-a716-446655440000&audio_file_path=mock_input.wav
```

**Response:**
```json
{
  "call_id": "550e8400-e29b-41d4-a716-446655440000",
  "success": true,
  "stt": {
    "text": "Quiero hacer check-in en la habitación 304",
    "confidence": 0.95,
    "processing_time_ms": 1250
  },
  "nlp": {
    "intent": "check_in",
    "confidence": 0.92,
    "entities": [
      {"type": "room_number", "value": "304"}
    ]
  },
  "action": {
    "action_type": "check_in",
    "success": true,
    "response_text": "Bienvenido. Su check-in ha sido procesado.",
    "data": {
      "room_number": "304",
      "check_in_time": "2024-01-15T10:30:00Z"
    }
  },
  "tts": {
    "audio_url": "/audio/mock/call_123_1.mp3",
    "duration_seconds": 3.5,
    "processing_time_ms": 890
  },
  "call_status": "waiting_input",
  "turn_count": 1
}
```

### 📊 3. Estado de Llamada
```bash
GET http://localhost:8000/api/v1/call/status/550e8400-e29b-41d4-a716-446655440000
```

### 🧪 4. Test de Módulos

#### Test STT:
```bash
POST http://localhost:8000/api/v1/diagnostic/test-stt?audio_file_path=test.wav
```

#### Test NLP:
```bash
POST http://localhost:8000/api/v1/diagnostic/test-nlp?text=Quiero%20hacer%20check-in
```

#### Test TTS:
```bash
POST http://localhost:8000/api/v1/diagnostic/test-tts?text=Bienvenido%20al%20hotel
```

### Acceder a Documentación Interactiva

Abre tu navegador en:
- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

---

## Testing y Ejemplos

### Ejemplo Completo: Flujo de una Llamada

```bash
#!/bin/bash
# Script de prueba completo

BASE_URL="http://localhost:8000/api/v1"

echo "1️⃣ Recibiendo llamada..."
CALL_RESPONSE=$(curl -s -X POST "$BASE_URL/call/receive" \
  -H "Content-Type: application/json" \
  -d '{"caller_id": "+34612345678"}')

CALL_ID=$(echo $CALL_RESPONSE | jq -r '.call_id')
echo "✓ Call ID: $CALL_ID"

echo -e "\n2️⃣ Procesando entrada de usuario..."
curl -s -X GET "$BASE_URL/call/process-input?call_id=$CALL_ID&audio_file_path=mock_input.wav" | jq '.'

echo -e "\n3️⃣ Verificando estado de llamada..."
curl -s -X GET "$BASE_URL/call/status/$CALL_ID" | jq '.'

echo -e "\n4️⃣ Finalizando llamada..."
curl -s -X POST "$BASE_URL/call/end?call_id=$CALL_ID" | jq '.'
```

### Usando Python Requests

```python
import requests
import json

BASE_URL = "http://localhost:8000/api/v1"

# 1. Recibir llamada
response = requests.post(f"{BASE_URL}/call/receive", json={
    "caller_id": "+34612345678"
})
call_data = response.json()
call_id = call_data["call_id"]

print(f"✓ Llamada creada: {call_id}")

# 2. Procesar entrada
response = requests.get(f"{BASE_URL}/call/process-input", params={
    "call_id": call_id,
    "audio_file_path": "mock_input.wav"
})
result = response.json()

print(f"✓ Intent: {result['nlp']['intent']}")
print(f"✓ Response: {result['action']['response_text']}")

# 3. Finalizar
response = requests.post(f"{BASE_URL}/call/end", params={"call_id": call_id})
print(f"✓ Llamada finalizada")
```

### Cliente JavaScript/Fetch

```javascript
const BASE_URL = "http://localhost:8000/api/v1";

async function testIVR() {
  // Recibir llamada
  const callRes = await fetch(`${BASE_URL}/call/receive`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ caller_id: "+34612345678" })
  });
  const callData = await callRes.json();
  const callId = callData.call_id;

  console.log(`✓ Call ID: ${callId}`);

  // Procesar entrada
  const processRes = await fetch(
    `${BASE_URL}/call/process-input?call_id=${callId}&audio_file_path=mock_input.wav`
  );
  const result = await processRes.json();

  console.log(`✓ Intent: ${result.nlp.intent}`);
  console.log(`✓ Response: ${result.action.response_text}`);
}

testIVR();
```

---

## Integración con Asterisk

### Instalación de Asterisk

#### En Linux (Ubuntu/Debian):
```bash
sudo apt update
sudo apt install asterisk
sudo systemctl start asterisk
```

#### En Docker (Recomendado):
```bash
docker run -d \
  --name asterisk \
  -p 5038:5038 \
  -e "AMI_USER=admin" \
  -e "AMI_PASSWORD=admin" \
  asterisk:latest
```

### Configurar AMI

Editar `/etc/asterisk/manager.conf`:
```ini
[admin]
secret = admin
permit = 127.0.0.1/255.255.255.0
read = all
write = all
```

### Activar en IVR

```ini
# .env
AMI_ENABLED=true
AMI_HOST=localhost  # o IP de Asterisk
AMI_PORT=5038
AMI_USER=admin
AMI_PASSWORD=admin
```

### Cambiar a RealAMIClient

```python
# En orchestrator.py, cambiar:
self.ami_client = get_ami_client(
    enabled=True,  # Cambiar a True
    host=settings.AMI_HOST,
    ...
)
```

### Comandos AMI Típicos

```python
# Originate (iniciar llamada)
await ami_client.send_command(
    "Originate",
    Channel="SIP/2000",
    Exten="100",
    Context="default",
    Priority="1"
)

# Hangup (colgar)
await ami_client.send_command(
    "Hangup",
    Channel="SIP/2000-00000001"
)

# Redirect (transferir)
await ami_client.send_command(
    "Redirect",
    Channel="SIP/2000-00000001",
    Context="default",
    Exten="101",
    Priority="1"
)
```

---

## Roadmap

### ✅ Fase 1: MVP (Completado)
- [x] Estructura modular base
- [x] Orquestador central
- [x] NLP simulado (reglas)
- [x] STT/TTS mock
- [x] Integraciones mock
- [x] API REST completa

### 🔄 Fase 2: Integraciones Reales
- [ ] Integración Whisper real
- [ ] Google/Azure TTS
- [ ] AMI Asterisk real
- [ ] Base de datos PostgreSQL
- [ ] Redis caching
- [ ] Streaming de audio

### 🚀 Fase 3: Producción
- [ ] Escalabilidad (múltiples instancias)
- [ ] Load Balancer
- [ ] Monitoring (Prometheus)
- [ ] Logs (ELK Stack)
- [ ] Docker/Kubernetes
- [ ] CI/CD Pipeline
- [ ] Multi-idioma (EN, ES, FR)
- [ ] Análisis de sentimiento
- [ ] GPT-4 Integration

---

## Troubleshooting

### ❌ Error: "ModuleNotFoundError: No module named 'fastapi'"
**Solución:**
```bash
pip install -r requirements.txt
```

### ❌ Error: "Address already in use"
**Solución:**
```bash
# Cambiar puerto en .env
API_PORT=8001
```

### ❌ Error: "Cannot connect to AMI"
**Solución:**
```bash
# Verificar que AMI_ENABLED=false en .env si no tienes Asterisk
# O que Asterisk está corriendo en host:port correcto
```

### ❌ Error de importación circular
**Solución:**
```bash
# Regenerar estructura de paquetes
python -m py_compile ivr_system/**/*.py
```

---

## Documentación Adicional

- [ARQUITECTURA.md](./ARQUITECTURA.md) - Diseño completo del sistema
- [FastAPI Docs](https://fastapi.tiangolo.com/)
- [Pydantic Docs](https://docs.pydantic.dev/)
- [Whisper Docs](https://github.com/openai/whisper)
- [Asterisk Manager Interface](https://wiki.asterisk.org/wiki/display/AST/AMI+Overview)

---

## Contribuciones

Las contribuciones son bienvenidas. Por favor:

1. Fork el repositorio
2. Crea una rama (`git checkout -b feature/nueva-feature`)
3. Commit tus cambios (`git commit -m 'Add nueva feature'`)
4. Push a la rama (`git push origin feature/nueva-feature`)
5. Abre un Pull Request

---

## Licencia

Este proyecto está bajo la licencia MIT. Ver [LICENSE](LICENSE) para más detalles.

---

## Contacto

**Proyecto de Estadías - IVR Inteligente**

📧 Email: [tu-email@ejemplo.com](mailto:tu-email@ejemplo.com)
💼 LinkedIn: [Tu Perfil](https://linkedin.com/in/tu-perfil)

---

## Acknowledgments

- Gracias a la comunidad de FastAPI
- OpenAI por Whisper
- Asterisk Project por PBX
- Comunidad de Python

---

**Última actualización:** Enero 2024
**Versión:** 1.0.0
**Estado:** En Desarrollo 🚀
