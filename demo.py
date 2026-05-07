"""
Script de demostración interactivo del sistema IVR
Permite probar el sistema sin necesidad de cliente externo
"""

import asyncio
import sys
from pathlib import Path
from typing import Optional

# Agregar ruta al path para importar ivr_system
sys.path.insert(0, str(Path(__file__).parent))

# Comprobación de versión de Python mínima
MIN_PYTHON = (3, 10)
if sys.version_info < MIN_PYTHON:
    print(f"Este proyecto requiere Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]} o superior.\n" \
          "Usa Docker o instala una versión compatible: https://www.python.org/downloads/")
    sys.exit(1)

from ivr_system.core.orchestrator import CallOrchestrator
from ivr_system.models.schemas import CallReceiveRequest, IntentEnum
from ivr_system.config import settings
from ivr_system.modules.telephony import RealAMIClient
from ivr_system.modules.speech_to_text import WhisperSTTProvider


class IVRDemo:
    """Demostración interactiva del sistema IVR"""

    def __init__(self):
        """Inicializar demostración"""
        self.orchestrator = None
        self.current_call_id = None

    async def start(self):
        """Iniciar la demostración"""
        print("\n" + "="*80)
        print("🤖 DEMOSTRACIÓN DEL SISTEMA IVR INTELIGENTE")
        print("="*80 + "\n")

        # Inicializar orquestador
        self.orchestrator = CallOrchestrator()
        success = await self.orchestrator.initialize()

        if not success:
            print("❌ Error inicializando el sistema")
            return

        print("✅ Sistema inicializado correctamente")
        print(f"   Motor NLP: {settings.NLP_ENGINE}")
        print(f"   Industria: {settings.INDUSTRY_TYPE}")
        print(f"   Negocio: {settings.BUSINESS_NAME}")
        print(f"   Plugin: {self.orchestrator.plugin.name}\n")

        # Menú principal
        while True:
            print("\n" + "-"*80)
            print("MENÚ PRINCIPAL")
            print("-"*80)
            print("1. Nueva llamada")
            print("2. Procesar entrada de usuario")
            print("3. Ver estado de llamada actual")
            print("4. Listar llamadas activas")
            print("5. Finalizar llamada")
            print("6. Test de módulos")
            print("7. Test AMI real")
            print("8. Transcripción en vivo (VAD)")
            print("9. 🤖 Conversación IA interactiva")
            print("0. Salir")
            print("-"*80)

            choice = input("Selecciona una opción (0-9): ").strip()

            if choice == "1":
                await self._new_call()
            elif choice == "2":
                await self._process_input()
            elif choice == "3":
                await self._show_call_status()
            elif choice == "4":
                await self._list_active_calls()
            elif choice == "5":
                await self._end_call()
            elif choice == "6":
                await self._test_modules()
            elif choice == "7":
                await self._test_ami_connection()
            elif choice == "8":
                await self._realtime_transcription()
            elif choice == "9":
                await self._test_ai_conversation()
            elif choice == "0":
                await self._exit()
                break
            else:
                print("❌ Opción inválida")

    async def _new_call(self):
        """Crear una nueva llamada"""
        print("\n" + "📞 NUEVA LLAMADA")
        print("-"*80)

        caller_id = input("Ingresa el número telefónico (ej: +34612345678): ").strip()

        if not caller_id:
            caller_id = "+34612345678"  # Default

        try:
            request = CallReceiveRequest(caller_id=caller_id)
            session = await self.orchestrator.receive_call(request)

            self.current_call_id = session.call_id

            print(f"\n✅ Llamada creada exitosamente")
            print(f"   Call ID: {session.call_id}")
            print(f"   Caller: {session.caller_id}")
            print(f"   Estado: {session.status.value}")

        except Exception as e:
            print(f"❌ Error: {str(e)}")

    async def _process_input(self):
        """Procesar entrada de usuario"""
        if not self.current_call_id:
            print("❌ No hay llamada activa. Crea una primero.")
            return

        print("\n" + "🎙️ PROCESAR ENTRADA DE USUARIO")
        print("-"*80)
        print("Ejemplos de frases:")
        print("  • 'Quiero hacer check-in en la habitación 304'")
        print("  • 'Necesito servicio a la habitación'")
        print("  • 'Deseo hacer check-out'")
        print("  • 'Tengo una queja'")
        print("  • '¿Cuál es el horario del restaurante?'")
        print("-"*80)

        audio_file_path = input(
            "Ingresa la ruta del archivo de audio real (.wav/.mp3): "
        ).strip()

        if not audio_file_path:
            print("❌ Debes indicar un archivo de audio")
            return

        print(f"\n⏳ Procesando audio: '{audio_file_path}'...\n")

        try:
            result = await self.orchestrator.process_user_input(
                self.current_call_id,
                audio_file_path=audio_file_path
            )

            print("📊 RESULTADO DEL PROCESAMIENTO")
            print("-"*80)

            if result.get("success"):
                stt = result.get("stt", {})
                nlp = result.get("nlp", {})
                action = result.get("action", {})
                tts = result.get("tts", {})

                print(f"\n🎙️ SPEECH-TO-TEXT:")
                print(f"   Texto: {stt.get('text')}")
                print(f"   Confianza: {stt.get('confidence'):.1%}")

                print(f"\n🧠 NLP (Análisis de Intención):")
                print(f"   Intención: {nlp.get('intent')}")
                print(f"   Confianza: {nlp.get('confidence'):.1%}")
                if nlp.get('entities'):
                    print(f"   Entidades:")
                    for entity in nlp['entities']:
                        print(f"     • {entity['type']}: {entity['value']}")

                print(f"\n⚙️ ACCIÓN EJECUTADA:")
                print(f"   Tipo: {action.get('action_type')}")
                print(f"   Exitosa: {'✅ Sí' if action.get('success') else '❌ No'}")
                print(f"   Respuesta: {action.get('response_text')}")

                print(f"\n🔊 TEXT-TO-SPEECH:")
                print(f"   Audio: {tts.get('audio_url')}")
                print(f"   Duración: {tts.get('duration_seconds'):.2f}s")

                print(f"\n📱 ESTADO DE LLAMADA:")
                print(f"   Status: {result.get('call_status')}")
                print(f"   Turnos: {result.get('turn_count')}")

            else:
                print(f"❌ Error: {result.get('error')}")

        except Exception as e:
            print(f"❌ Error procesando: {str(e)}")

    async def _show_call_status(self):
        """Mostrar estado de la llamada actual"""
        if not self.current_call_id:
            print("❌ No hay llamada activa")
            return

        print("\n" + "📊 ESTADO DE LLAMADA ACTUAL")
        print("-"*80)

        try:
            session = self.orchestrator.get_call_session(self.current_call_id)

            if not session:
                print("❌ Sesión no encontrada")
                return

            from datetime import datetime
            duration = (datetime.now() - session.start_time).total_seconds()

            print(f"Call ID: {session.call_id}")
            print(f"Caller: {session.caller_id}")
            print(f"Estado: {session.status.value}")
            print(f"Duración: {duration:.1f}s")
            print(f"Turnos: {session.context.turn_count}")
            print(f"Habitación: {session.context.room_number or 'No registrada'}")
            print(f"Usuario: {session.context.user_name or 'Anónimo'}")

            if session.intent_history:
                print(f"\nHistorial de Intenciones:")
                for i, intent in enumerate(session.intent_history, 1):
                    print(f"  {i}. {intent.intent.value} (confianza: {intent.confidence:.1%})")

        except Exception as e:
            print(f"❌ Error: {str(e)}")

    async def _list_active_calls(self):
        """Listar todas las llamadas activas"""
        print("\n" + "📞 LLAMADAS ACTIVAS")
        print("-"*80)

        try:
            active_calls = self.orchestrator.get_active_calls()

            if not active_calls:
                print("No hay llamadas activas")
                return

            print(f"Total de llamadas activas: {len(active_calls)}\n")

            for call_id, session in active_calls.items():
                from datetime import datetime
                duration = (datetime.now() - session.start_time).total_seconds()

                print(f"📱 {session.caller_id}")
                print(f"   ID: {call_id[:8]}...")
                print(f"   Estado: {session.status.value}")
                print(f"   Duración: {duration:.1f}s")
                print(f"   Turnos: {session.context.turn_count}")
                print()

        except Exception as e:
            print(f"❌ Error: {str(e)}")

    async def _end_call(self):
        """Finalizar la llamada actual"""
        if not self.current_call_id:
            print("❌ No hay llamada activa")
            return

        print("\n" + "🔚 FINALIZAR LLAMADA")
        print("-"*80)

        try:
            result = await self.orchestrator.end_call(self.current_call_id)

            print("✅ Llamada finalizada")
            print(f"   Duración: {result.get('duration_seconds', 0):.1f}s")
            print(f"   Turnos: {result.get('turn_count', 0)}")
            print(f"   Intenciones: {result.get('intents_detected', 0)}")

            self.current_call_id = None

        except Exception as e:
            print(f"❌ Error: {str(e)}")

    async def _test_modules(self):
        """Probar módulos individuales"""
        print("\n" + "🧪 TEST DE MÓDULOS")
        print("-"*80)
        print("1. Test STT")
        print("2. Test NLP")
        print("3. Test TTS")
        print("4. Volver")
        print("-"*80)

        choice = input("Selecciona módulo a probar: ").strip()

        if choice == "1":
            await self._test_stt()
        elif choice == "2":
            await self._test_nlp()
        elif choice == "3":
            await self._test_tts()

    async def _test_stt(self):
        """Test de STT"""
        print("\n" + "🎙️ TEST: SPEECH-TO-TEXT")
        print("-"*80)

        try:
            from ivr_system.models.schemas import STTRequest

            audio_file_path = input(
                "Ingresa la ruta del audio real para transcribir (.wav recomendado; .mp3 requiere ffmpeg): "
            ).strip()

            if not audio_file_path:
                print("❌ Debes indicar un archivo de audio")
                return

            request = STTRequest(
                call_id="test-stt",
                audio_file_path=audio_file_path
            )

            result = await self.orchestrator.stt_provider.transcribe(request)

            print(f"✅ STT completado")
            print(f"   Texto: {result.text}")
            print(f"   Confianza: {result.confidence:.1%}")
            print(f"   Tiempo: {result.processing_time_ms:.0f}ms")

        except Exception as e:
            print(f"❌ Error: {str(e)}")

    async def _test_ami_connection(self):
        """Probar conexión AMI real"""
        print("\n" + "📡 TEST: CONEXIÓN AMI")
        print("-"*80)

        host = input(f"Host AMI [{settings.AMI_HOST}]: ").strip() or settings.AMI_HOST
        port_value = input(f"Puerto AMI [{settings.AMI_PORT}]: ").strip()
        user = input(f"Usuario AMI [{settings.AMI_USER}]: ").strip() or settings.AMI_USER
        password = input("Password AMI [oculto]: ").strip() or settings.AMI_PASSWORD

        try:
            port = int(port_value) if port_value else settings.AMI_PORT
        except ValueError:
            print("❌ Puerto inválido")
            return

        client = RealAMIClient(
            host=host,
            port=port,
            user=user,
            password=password,
        )

        try:
            connected = await client.connect()

            if not connected:
                print("❌ No se pudo conectar a AMI")
                return

            print("✅ Conexión AMI establecida")

            ping_result = await client.send_command("Ping")
            print(f"   Respuesta Ping: {ping_result}")

            await client.disconnect()
            print("✅ Conexión AMI cerrada correctamente")

        except Exception as e:
            print(f"❌ Error AMI: {str(e)}")

    async def _realtime_transcription(self):
        """Transcripción en tiempo real con detección automática de voz (VAD)"""
        print("\n" + "🎙️ TRANSCRIPCIÓN EN TIEMPO REAL (VAD)")
        print("-"*80)

        if not isinstance(self.orchestrator.stt_provider, WhisperSTTProvider):
            print("❌ Esta función requiere STT_PROVIDER=whisper")
            return

        try:
            import sounddevice as sd
        except ImportError:
            print("❌ Instala sounddevice: pip install sounddevice")
            return

        language = input(f"Idioma [{settings.STT_LANGUAGE}]: ").strip() or settings.STT_LANGUAGE

        print(f"\n{'='*80}")
        print("📋 INSTRUCCIONES:")
        print("  • Habla con naturalidad al micrófono")
        print("  • El sistema detecta AUTOMÁTICAMENTE cuándo empiezas y dejas de hablar")
        print("  • No necesitas presionar nada — solo habla y espera")
        print("  • Pulsa Ctrl+C para detener")
        print(f"{'='*80}")
        print(f"\n⚙️ Configuración VAD:")
        print(f"   Silencio para fin de frase: {settings.VAD_SILENCE_THRESHOLD_SEC}s")
        print(f"   Mínimo de voz: {settings.VAD_MIN_SPEECH_SEC}s")
        print(f"   Pre-roll: {settings.VAD_PRE_ROLL_SEC}s")
        print(f"   Modelo Whisper: {settings.WHISPER_MODEL}")
        print()

        phrase_count = 0
        first_listen = True

        def on_listening():
            nonlocal first_listen
            if first_listen:
                print("🔴 Escuchando... (habla cuando quieras)")
                first_listen = False

        def on_processing():
            print("   ⏳ Procesando frase...")

        try:
            async for result in self.orchestrator.stt_provider.transcribe_stream(
                call_id="live",
                language=language,
                on_listening=on_listening,
                on_processing=on_processing,
            ):
                phrase_count += 1
                print(f"\n   ✅ Frase {phrase_count}:")
                print(f"      Texto: {result.text}")
                print(f"      Confianza: {result.confidence:.1%}")
                print(f"      Tiempo: {result.processing_time_ms:.0f}ms")
                print()
                print("🔴 Escuchando... (habla cuando quieras)")

        except KeyboardInterrupt:
            print(f"\n\n{'='*80}")
            print(f"✅ Transcripción detenida — {phrase_count} frases transcritas")
            print(f"{'='*80}")
        except Exception as e:
            print(f"❌ Error en transcripción: {str(e)}")

    async def _test_nlp(self):
        """Test de NLP"""
        print("\n" + "🧠 TEST: NLP")
        print("-"*80)
        print(f"Motor activo: {type(self.orchestrator.nlp_engine).__name__}")
        print()

        text = input("Ingresa texto a analizar: ").strip()

        if not text:
            print("❌ Texto vacío")
            return

        try:
            print("⏳ Analizando...")
            result = await self.orchestrator.nlp_engine.process_text(text)

            print(f"\n✅ NLP completado")
            print(f"   Intención: {result.intent.value}")
            print(f"   Confianza: {result.confidence:.1%}")

            if result.entities:
                print(f"   Entidades:")
                for entity in result.entities:
                    print(f"     • {entity.type}: {entity.value}")

            if result.suggested_response:
                print(f"\n   💬 Respuesta sugerida por IA:")
                print(f"   \"{result.suggested_response}\"")

        except Exception as e:
            print(f"❌ Error: {str(e)}")

    async def _test_tts(self):
        """Test de TTS"""
        print("\n" + "🔊 TEST: TEXT-TO-SPEECH")
        print("-"*80)

        text = input("Ingresa texto a convertir a voz: ").strip()

        if not text:
            print("❌ Texto vacío")
            return

        try:
            from ivr_system.models.schemas import TTSRequest

            request = TTSRequest(
                call_id="test-tts",
                text=text
            )

            result = await self.orchestrator.tts_provider.synthesize(request)

            print(f"\n✅ TTS completado")
            print(f"   Audio: {result.audio_url}")
            print(f"   Duración: {result.duration_seconds:.2f}s")
            print(f"   Tiempo: {result.processing_time_ms:.0f}ms")

        except Exception as e:
            print(f"❌ Error: {str(e)}")

    async def _test_ai_conversation(self):
        """Test interactivo de conversación con IA (texto y/o voz)"""
        print("\n" + "🤖 CONVERSACIÓN IA INTERACTIVA")
        print("="*80)
        print(f"Motor NLP: {type(self.orchestrator.nlp_engine).__name__}")
        print(f"Industria: {settings.INDUSTRY_TYPE}")
        print(f"Plugin: {self.orchestrator.plugin.name}")
        print(f"TTS: {type(self.orchestrator.tts_provider).__name__}")
        print("="*80)

        # Verificar disponibilidad de Ollama si está configurado
        engine = self.orchestrator.nlp_engine
        engine_name = type(engine).__name__

        if engine_name == "OllamaNLPEngine":
            print("\n⏳ Verificando conexión con Ollama...")
            available = await engine.check_availability()
            if available:
                print(f"✅ Ollama conectado — modelo: {engine.model}")
            else:
                print(f"❌ Ollama no disponible en {engine.base_url}")
                print("   Asegúrate de que Ollama esté corriendo: ollama serve")
                print(f"   Y que el modelo esté descargado: ollama pull {engine.model}")
                return
        else:
            print(f"\n⚠️ Motor NLP: {engine_name} (sin IA)")

        # Verificar TTS con voz
        tts = self.orchestrator.tts_provider
        tts_name = type(tts).__name__
        has_voice = tts_name == "EdgeTTSProvider"

        if has_voice:
            print(f"🔊 Voz activa: {tts.voice}")
        else:
            print("🔇 TTS mock — sin voz real (configura TTS_PROVIDER=edge en .env)")

        # Verificar si tiene micrófono para voz
        has_mic = isinstance(self.orchestrator.stt_provider, WhisperSTTProvider)
        has_silero = has_mic and getattr(self.orchestrator.stt_provider, 'vad_model', None) is not None

        if has_silero:
            print("🧠 VAD Inteligente: Silero (detecta solo voz humana, ignora ruido)")
        elif has_mic:
            print("📢 VAD Básico: detección por volumen")

        # Elegir modo
        print("\n📋 MODOS:")
        print("  1. Escribir texto (teclado)")
        if has_mic:
            print("  2. Hablar por micrófono (voz completa)")
        mode = input("\nSelecciona modo [1]: ").strip() or "1"

        use_voice_input = mode == "2" and has_mic

        print()
        if use_voice_input:
            print("🎙️ MODO VOZ COMPLETA: Habla → IA analiza → Te responde con voz")
            print("   Pulsa Ctrl+C para detener")
        else:
            print("⌨️ MODO TEXTO: Escribe lo que diría el cliente")
            if has_voice:
                print("   La IA te responderá CON VOZ por las bocinas")
            print("   Escribe 'salir' para terminar")
        print("-"*80)

        turn = 0

        # Limpiar historial de conversación anterior
        engine = self.orchestrator.nlp_engine
        if hasattr(engine, 'clear_history'):
            engine.clear_history()

        # Mensaje de bienvenida con voz
        welcome = self.orchestrator.plugin.get_welcome_message()
        print(f"\n🤖 IVR: \"{welcome}\"")
        if has_voice:
            try:
                await tts.speak(welcome)
            except Exception as e:
                print(f"   (error audio: {e})")
        print()

        if use_voice_input:
            # MODO VOZ COMPLETA
            try:
                async for stt_result in self.orchestrator.stt_provider.transcribe_stream(
                    call_id="conversation",
                    language=settings.STT_LANGUAGE,
                    on_listening=lambda: print("🔴 Escuchando..."),
                    on_processing=lambda: print("   ⏳ Transcribiendo..."),
                ):
                    if not stt_result.text:
                        continue

                    turn += 1
                    user_text = stt_result.text
                    print(f"\n📞 Cliente (voz): \"{user_text}\"")
                    print(f"   ⏳ IA procesando...")

                    result = await self.orchestrator.nlp_engine.process_text(user_text)

                    print(f"   📊 Intent: {result.intent.value} ({result.confidence:.0%})")

                    response_text = result.suggested_response or "No pude entender, ¿podría repetir?"
                    print(f"\n🤖 IVR: \"{response_text}\"")

                    if has_voice:
                        try:
                            await tts.speak(response_text)
                        except Exception as e:
                            print(f"   (error audio: {e})")
                    print()

            except KeyboardInterrupt:
                pass

        else:
            # MODO TEXTO
            while True:
                user_input = input("📞 Cliente: ").strip()

                if not user_input:
                    continue
                if user_input.lower() in ("salir", "exit", "quit"):
                    break

                turn += 1

                try:
                    print("   ⏳ Procesando...")
                    result = await self.orchestrator.nlp_engine.process_text(user_input)

                    print(f"\n   📊 Análisis (turno {turn}):")
                    print(f"      Intención: {result.intent.value}")
                    print(f"      Confianza: {result.confidence:.1%}")

                    if result.entities:
                        print(f"      Entidades:")
                        for e in result.entities:
                            print(f"        • {e.type}: {e.value}")

                    response_text = result.suggested_response
                    if response_text:
                        print(f"\n   🤖 IVR: \"{response_text}\"")

                        # Hablar la respuesta si TTS está activo
                        if has_voice:
                            try:
                                await tts.speak(response_text)
                            except Exception as e:
                                print(f"   (error audio: {e})")
                    else:
                        print(f"\n   🤖 IVR: (sin respuesta sugerida)")

                    print()

                except Exception as e:
                    print(f"   ❌ Error: {str(e)}\n")

        print(f"\n{'='*80}")
        print(f"✅ Conversación terminada — {turn} turnos")
        print(f"{'='*80}")

    async def _exit(self):
        """Salir de la demostración"""
        print("\n" + "="*80)
        print("Apagando sistema...")
        await self.orchestrator.shutdown()
        print("✅ Sistema detenido")
        print("="*80 + "\n")


async def main():
    """Función principal"""
    try:
        demo = IVRDemo()
        await demo.start()
    except KeyboardInterrupt:
        print("\n\n❌ Interrumpido por el usuario")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Error fatal: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
