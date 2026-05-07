# 🚀 GUÍA DE INICIO RÁPIDO

## 5 Minutos para que funcione el sistema

### Paso 1: Preparar el Entorno (1 minuto)

#### Windows (PowerShell):
```powershell
# Navega a la carpeta del proyecto
cd "c:\Users\cod_z\Documents\Proyecto estadia"

# Crear entorno virtual
python -m venv venv

# Activar entorno
.\venv\Scripts\Activate

# Deberías ver (venv) en tu terminal
```

#### macOS/Linux:
```bash
cd ~/Proyecto\ estadia
python3 -m venv venv
source venv/bin/activate
```

### Paso 2: Instalar Dependencias (2 minutos)

```bash
# Actualizar pip
pip install --upgrade pip

# Instalar dependencias
pip install -r requirements.txt
```

### Paso 3: Configuración Básica (30 segundos)

```bash
# Copiar configuración de ejemplo
cp .env.example .env

# En Windows:
copy .env.example .env
```

El archivo `.env` ya viene preconfigurado con valores por defecto que funcionan.

### Paso 4: Verificar Instalación (30 segundos)

```bash
# Ejecutar verificación
python check_installation.py
```

Deberías ver:
```
✅ INSTALACIÓN LISTA!

Próximo paso: ejecuta
  python -m uvicorn ivr_system.main:app --reload

O usa el script de demostración:
  python demo.py
```

---

## Opción A: Ejecutar Servidor FastAPI

### Terminal:
```bash
# Desde la carpeta raíz del proyecto
python -m uvicorn ivr_system.main:app --reload
```

### Output esperado:
```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete
```

### Usar el API:
Abre en tu navegador:
- **Documentación interactiva:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

---

## Opción B: Usar Demostración Interactiva (RECOMENDADO)

### Terminal:
```bash
python demo.py
```

### Menú:
```
🤖 DEMOSTRACIÓN DEL SISTEMA IVR INTELIGENTE

MENÚ PRINCIPAL
1. Nueva llamada
2. Procesar entrada de usuario
3. Ver estado de llamada actual
4. Listar llamadas activas
5. Finalizar llamada
6. Test de módulos
7. Salir
```

### Ejemplo de flujo:
```
1. Selecciona "1" → Nueva llamada
2. Ingresa: +34612345678
3. Selecciona "2" → Procesar entrada
4. Escribe: "Quiero hacer check-in en la habitación 304"
5. El sistema procesará:
   ✅ STT: Reconocer el texto
   ✅ NLP: Detectar intención "check_in"
   ✅ ACTION: Ejecutar check-in
   ✅ TTS: Generar respuesta de voz
6. Verás toda la información procesada
```

---

## Test Rápido con cURL

### Terminal 1 (Servidor):
```bash
python -m uvicorn ivr_system.main:app --reload
```

### Terminal 2 (Cliente):

#### 1. Health Check:
```bash
curl http://localhost:8000/health
```

#### 2. Recibir llamada:
```bash
curl -X POST http://localhost:8000/api/v1/call/receive \
  -H "Content-Type: application/json" \
  -d "{\"caller_id\": \"+34612345678\"}"
```

Copia el `call_id` de la respuesta.

#### 3. Procesar entrada:
```bash
curl "http://localhost:8000/api/v1/call/process-input?call_id=<PASTE_CALL_ID>&audio_file_path=mock.wav"
```

---

## Estructura Rápida

```
Proyecto estadia/
├── ivr_system/           ← Código principal
│   ├── main.py          ← FastAPI app
│   ├── config.py        ← Configuración
│   ├── core/
│   │   └── orchestrator.py ← Orquestador central
│   ├── modules/         ← Módulos (STT, NLP, TTS, etc)
│   └── api/
│       └── routes.py    ← Endpoints REST
├── requirements.txt     ← Dependencias
├── .env.example        ← Configuración ejemplo
├── demo.py            ← Demostración interactiva
├── README.md          ← Documentación completa
└── ARQUITECTURA.md    ← Diseño del sistema
```

---

## Próximos Pasos

### 1. Explorar la Documentación
- Lee [README.md](README.md) para guía completa
- Lee [ARQUITECTURA.md](ARQUITECTURA.md) para diseño técnico

### 2. Personalizar el Sistema
Edita los archivos en `ivr_system/modules/` para:
- Cambiar reglas de NLP
- Agregar nuevas intenciones
- Modificar respuestas

### 3. Integrar APIs Reales
En `ivr_system/modules/actions/__init__.py`:
- Reemplazar `_call_pms_api()` con API real
- Conectar con tu base de datos
- Integrar otros servicios

### 4. Activar Asterisk/AMI
En `.env`:
```ini
AMI_ENABLED=true
AMI_HOST=tu_asterisk_ip
AMI_PORT=5038
```

---

## Troubleshooting Rápido

### ❌ "No module named 'fastapi'"
```bash
# Solución:
pip install -r requirements.txt
```

### ❌ "Address already in use"
```bash
# Cambiar puerto en .env:
API_PORT=8001

# O ejecutar:
python -m uvicorn ivr_system.main:app --port 8001
```

### ❌ Error de activación de venv en Windows
```powershell
# Si sale error de ejecución, usa:
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

---

## Comandos Útiles

```bash
# Verificar instalación
python check_installation.py

# Ejecutar servidor
python -m uvicorn ivr_system.main:app --reload

# Ejecutar demo interactiva
python demo.py

# Ejecutar en puerto diferente
python -m uvicorn ivr_system.main:app --port 8001

# Instalar nueva dependencia
pip install nombre_paquete

# Ver dependencias instaladas
pip list

# Actualizar todas las dependencias
pip install -r requirements.txt --upgrade
```

---

## Archivos Importantes

| Archivo | Descripción |
|---------|-------------|
| `ivr_system/main.py` | Aplicación FastAPI principal |
| `ivr_system/config.py` | Configuración centralizada |
| `ivr_system/core/orchestrator.py` | Orquestador del sistema |
| `ivr_system/modules/` | Módulos de procesamiento |
| `ivr_system/api/routes.py` | Endpoints REST |
| `requirements.txt` | Dependencias Python |
| `.env` | Variables de entorno (crear desde .env.example) |
| `demo.py` | Programa de demostración interactivo |

---

## API Endpoints Principales

```
GET    /health                           → Estado del sistema
GET    /docs                             → Documentación Swagger
POST   /api/v1/call/receive              → Recibir llamada
GET    /api/v1/call/process-input        → Procesar entrada usuario
GET    /api/v1/call/status/{call_id}     → Estado de llamada
POST   /api/v1/call/end                  → Finalizar llamada
GET    /api/v1/calls/active              → Llamadas activas
POST   /api/v1/diagnostic/test-stt       → Test STT
POST   /api/v1/diagnostic/test-nlp       → Test NLP
POST   /api/v1/diagnostic/test-tts       → Test TTS
```

---

## ¿Necesitas Ayuda?

- 📖 Lee [README.md](README.md) para documentación completa
- 🏗️ Lee [ARQUITECTURA.md](ARQUITECTURA.md) para entender el diseño
- 🔗 Visita [FastAPI Docs](https://fastapi.tiangolo.com/)
- 🤖 Visita [Pydantic Docs](https://docs.pydantic.dev/)

---

## Nota Importante

**Este es un MVP (Minimum Viable Product) funcional.**

Las integraciones con Asterisk/Whisper/APIs reales están:
- ✅ **Diseñadas** y **documentadas**
- ✅ **Estructuradas** para integración fácil
- 🔲 **Mockeadas** para que funcione sin dependencias externas

Para activar Asterisk real o Whisper:
1. Instala las dependencias reales
2. Cambia los valores en `.env`
3. Cambia `*Provider` en los módulos

¡**El código está listo para escalar a producción!** 🚀

---

**¡Ahora estás listo para comenzar!**
Ejecuta: `python demo.py`
