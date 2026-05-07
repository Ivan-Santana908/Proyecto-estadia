"""
Módulo de Telefonía (AMI - Asterisk Manager Interface)
Gestiona la comunicación con PBX Asterisk
"""

import logging
from typing import Optional, Dict, Any, Callable, List
from abc import ABC, abstractmethod
from datetime import datetime
import asyncio
from uuid import uuid4


logger = logging.getLogger(__name__)


class AMIClient(ABC):
    """
    Clase abstracta para cliente de AMI
    Define interfaz para comunicación con Asterisk
    """

    @abstractmethod
    async def connect(self) -> bool:
        """
        Conectar al servidor AMI
        
        Returns:
            bool: Éxito de conexión
        """
        pass

    @abstractmethod
    async def disconnect(self) -> bool:
        """
        Desconectar del servidor AMI
        
        Returns:
            bool: Éxito de desconexión
        """
        pass

    @abstractmethod
    async def send_command(self, command: str, **kwargs) -> Dict[str, Any]:
        """
        Enviar comando a Asterisk
        
        Args:
            command: Comando AMI
            **kwargs: Parámetros del comando
            
        Returns:
            Dict con respuesta
        """
        pass


class MockAMIClient(AMIClient):
    """
    Cliente AMI simulado para desarrollo y pruebas.
    No requiere servidor Asterisk real.
    """

    def __init__(self, host: str = "localhost", port: int = 5038,
                 user: str = "admin", password: str = "admin"):
        """
        Inicializar cliente AMI mock
        
        Args:
            host: Host del servidor AMI
            port: Puerto del servidor AMI
            user: Usuario de AMI
            password: Contraseña de AMI
        """
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.logger = logging.getLogger(__name__)
        self.is_connected = False
        self.event_handlers: List[Callable] = []
        
        self.logger.info(
            f"Inicializado MockAMIClient - "
            f"{host}:{port} usuario:{user}"
        )

    async def connect(self) -> bool:
        """
        Simular conexión a AMI
        
        Returns:
            bool: Siempre True en mock
        """
        try:
            self.logger.info("Conectando a AMI (MOCK)...")
            await asyncio.sleep(0.1)  # Simular latencia
            self.is_connected = True
            self.logger.info("Conectado a AMI exitosamente")
            return True
        except Exception as e:
            self.logger.error(f"Error conectando: {str(e)}")
            return False

    async def disconnect(self) -> bool:
        """
        Simular desconexión de AMI
        
        Returns:
            bool: Siempre True en mock
        """
        try:
            self.logger.info("Desconectando de AMI...")
            self.is_connected = False
            self.logger.info("Desconectado de AMI")
            return True
        except Exception as e:
            self.logger.error(f"Error desconectando: {str(e)}")
            return False

    async def send_command(self, command: str, **kwargs) -> Dict[str, Any]:
        """
        Simular envío de comando a Asterisk
        
        Args:
            command: Nombre del comando (GetConfig, Originate, etc.)
            **kwargs: Parámetros del comando
            
        Returns:
            Dict con respuesta simulada
        """
        if not self.is_connected:
            raise RuntimeError("No conectado a AMI")
        
        self.logger.info(
            f"Comando AMI simulado: {command} con params: {kwargs}"
        )
        
        # Simular respuestas por comando
        if command == "Originate":
            # Simular originación de llamada
            return await self._mock_originate(**kwargs)
        elif command == "Hangup":
            # Simular cuelgue
            return await self._mock_hangup(**kwargs)
        elif command == "Redirect":
            # Simular redirección
            return await self._mock_redirect(**kwargs)
        elif command == "PlayDTMF":
            # Simular reproducción de DTMF
            return await self._mock_play_dtmf(**kwargs)
        elif command == "GetConfig":
            # Simular obtención de configuración
            return await self._mock_get_config(**kwargs)
        elif command == "Ping":
            return await self._mock_ping(**kwargs)
        else:
            self.logger.warning(f"Comando desconocido: {command}")
            return {"Response": "Error", "Message": "Unknown command"}

    async def _mock_originate(self, **kwargs) -> Dict[str, Any]:
        """
        Simular comando Originate
        Inicia una llamada desde Asterisk
        """
        await asyncio.sleep(0.05)
        return {
            "Response": "Success",
            "Message": "Originate started",
            "Uniqueid": f"call-{datetime.now().timestamp()}"
        }

    async def _mock_hangup(self, **kwargs) -> Dict[str, Any]:
        """Simular comando Hangup"""
        await asyncio.sleep(0.03)
        return {
            "Response": "Success",
            "Message": "Hangup successful"
        }

    async def _mock_redirect(self, **kwargs) -> Dict[str, Any]:
        """Simular comando Redirect"""
        await asyncio.sleep(0.05)
        return {
            "Response": "Success",
            "Message": "Redirect successful"
        }

    async def _mock_play_dtmf(self, **kwargs) -> Dict[str, Any]:
        """Simular comando PlayDTMF"""
        await asyncio.sleep(0.02)
        return {
            "Response": "Success",
            "Message": "DTMF enqueued"
        }

    async def _mock_get_config(self, **kwargs) -> Dict[str, Any]:
        """Simular comando GetConfig"""
        await asyncio.sleep(0.1)
        return {
            "Response": "Success",
            "Filename": kwargs.get("Filename", "unknown"),
            "Category": "Test"
        }

    async def _mock_ping(self, **kwargs) -> Dict[str, Any]:
        """Simular comando Ping"""
        await asyncio.sleep(0.02)
        return {
            "Response": "Success",
            "Ping": "Pong"
        }

    def register_event_handler(self, handler: Callable) -> None:
        """
        Registrar manejador de eventos
        
        Args:
            handler: Función callable que maneja eventos
        """
        self.event_handlers.append(handler)
        self.logger.info(f"Event handler registrado: {handler.__name__}")

    async def emit_mock_event(self, event_type: str, **data) -> None:
        """
        Emitir evento simulado (para testing)
        
        Args:
            event_type: Tipo de evento
            **data: Datos del evento
        """
        event = {
            "Event": event_type,
            "Timestamp": datetime.now().isoformat(),
            **data
        }
        
        for handler in self.event_handlers:
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(event)
                else:
                    handler(event)
            except Exception as e:
                self.logger.error(
                    f"Error en event handler: {str(e)}", exc_info=True
                )


class RealAMIClient(AMIClient):
    """
    Cliente AMI real para comunicación con Asterisk.
    Implementación ligera usando asyncio + socket TCP.
    """

    def __init__(self, host: str = "localhost", port: int = 5038,
                 user: str = "admin", password: str = "admin"):
        """
        Inicializar cliente AMI real
        
        Args:
            host: Host del servidor Asterisk
            port: Puerto AMI
            user: Usuario AMI
            password: Contraseña AMI
        """
        self.logger = logging.getLogger(__name__)
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.reader: Optional[asyncio.StreamReader] = None
        self.writer: Optional[asyncio.StreamWriter] = None
        self.is_connected = False
        self._io_lock = asyncio.Lock()
        
        self.logger.info(
            f"Configurado cliente AMI real - "
            f"{host}:{port} usuario:{user}"
        )

    async def connect(self) -> bool:
        """
        Conectar a Asterisk via AMI
        
        Returns:
            bool: Éxito de conexión
        """
        try:
            self.reader, self.writer = await asyncio.open_connection(
                self.host,
                self.port,
            )

            await self._read_message(timeout=5.0)

            response = await self._send_action(
                "Login",
                Username=self.user,
                Secret=self.password,
                Events="on",
            )

            if response.get("Response", "").lower() != "success":
                raise RuntimeError(response.get("Message", "Login failed"))

            self.is_connected = True
            self.logger.info("Conectado a AMI correctamente")
            return True
        except Exception as e:
            self.logger.error(f"Error conectando: {str(e)}", exc_info=True)
            await self.disconnect()
            return False

    async def disconnect(self) -> bool:
        """Desconectar de Asterisk"""
        try:
            if self.writer is not None:
                try:
                    if self.is_connected:
                        await self._send_action("Logoff")
                except Exception:
                    pass

                self.writer.close()
                await self.writer.wait_closed()

            self.reader = None
            self.writer = None
            self.is_connected = False
            return True
        except Exception as e:
            self.logger.error(f"Error desconectando AMI: {str(e)}", exc_info=True)
            return False

    def _build_action_payload(self, action: str, **kwargs) -> bytes:
        """
        Construir un payload AMI con el formato Action/Headers.
        """
        headers = {
            "Action": action,
            "ActionID": kwargs.pop("ActionID", str(uuid4())),
            **kwargs,
        }

        lines = [f"{key}: {value}" for key, value in headers.items()]
        return ("\r\n".join(lines) + "\r\n\r\n").encode("utf-8")

    async def _read_message(self, timeout: float = 10.0) -> Dict[str, Any]:
        """
        Leer un mensaje AMI hasta la línea en blanco final.
        """
        if self.reader is None:
            raise RuntimeError("AMI reader no inicializado")

        lines: List[str] = []

        while True:
            raw_line = await asyncio.wait_for(self.reader.readline(), timeout=timeout)
            if not raw_line:
                break

            line = raw_line.decode("utf-8", errors="ignore").strip()
            if not line:
                break

            lines.append(line)

        response: Dict[str, Any] = {}
        for line in lines:
            if ":" not in line:
                continue

            key, value = line.split(":", 1)
            response[key.strip()] = value.strip()

        return response

    async def _send_action(self, action: str, **kwargs) -> Dict[str, Any]:
        """
        Enviar una acción AMI y leer la respuesta asociada.
        """
        if self.writer is None or self.reader is None:
            raise RuntimeError("No conectado a AMI")

        payload = self._build_action_payload(action, **kwargs)

        async with self._io_lock:
            self.writer.write(payload)
            await self.writer.drain()
            return await self._read_message(timeout=10.0)

    async def send_command(self, command: str, **kwargs) -> Dict[str, Any]:
        """Enviar comando real a Asterisk."""
        if not self.is_connected:
            raise RuntimeError("No conectado a AMI")

        self.logger.info("Enviando comando AMI real: %s %s", command, kwargs)
        return await self._send_action(command, **kwargs)


class CallManager:
    """
    Gestor de llamadas de alto nivel.
    Abstrae la comunicación con AMI.
    """

    def __init__(self, ami_client: AMIClient):
        """
        Inicializar gestor de llamadas
        
        Args:
            ami_client: Instancia de AMIClient
        """
        self.ami_client = ami_client
        self.logger = logging.getLogger(__name__)
        self.active_calls: Dict[str, Dict[str, Any]] = {}

    async def initialize(self) -> bool:
        """
        Inicializar el gestor (conectar a AMI)
        
        Returns:
            bool: Éxito
        """
        return await self.ami_client.connect()

    async def disconnect(self) -> bool:
        """Desconectar del gestor"""
        return await self.ami_client.disconnect()

    async def transfer_call(
        self, channel: str, context: str, extension: str, priority: int = 1
    ) -> Dict[str, Any]:
        """
        Transferir una llamada a otra extensión
        
        Args:
            channel: Canal de la llamada
            context: Contexto de destino
            extension: Extensión de destino
            priority: Prioridad
            
        Returns:
            Dict con resultado
        """
        self.logger.info(
            f"Transferiendo llamada {channel} a "
            f"{context}/{extension}"
        )
        
        result = await self.ami_client.send_command(
            "Redirect",
            Channel=channel,
            Context=context,
            Exten=extension,
            Priority=priority
        )
        
        return result

    async def end_call(self, channel: str) -> Dict[str, Any]:
        """
        Finalizar una llamada
        
        Args:
            channel: Canal de la llamada
            
        Returns:
            Dict con resultado
        """
        self.logger.info(f"Finalizando llamada {channel}")
        
        result = await self.ami_client.send_command(
            "Hangup",
            Channel=channel
        )
        
        return result

    async def play_audio(
        self, channel: str, audio_file: str
    ) -> Dict[str, Any]:
        """
        Reproducir archivo de audio en una llamada
        
        Args:
            channel: Canal de la llamada
            audio_file: Ruta del archivo de audio
            
        Returns:
            Dict con resultado
        """
        self.logger.info(f"Reproduciendo audio {audio_file} en {channel}")
        
        # En AMI se usaría Application y data específicos
        # Por ahora es simulado
        result = await self.ami_client.send_command(
            "Originate",
            Channel=f"Local/{audio_file}@playback"
        )
        
        return result

    def register_event_handler(self, handler: Callable) -> None:
        """
        Registrar handler de eventos
        
        Args:
            handler: Función que maneja eventos
        """
        self.ami_client.register_event_handler(handler)


def get_ami_client(enabled: bool = False, host: str = "localhost",
                   port: int = 5038, user: str = "admin",
                   password: str = "admin") -> AMIClient:
    """
    Factory function para obtener cliente AMI
    
    Args:
        enabled: Si AMI real está habilitado
        host: Host del servidor
        port: Puerto
        user: Usuario
        password: Contraseña
        
    Returns:
        Instancia de AMIClient (mock o real)
    """
    logger.info(f"Obteniendo cliente AMI - enabled: {enabled}")
    
    if enabled:
        logger.warning("Usando RealAMIClient - asegúrate de tener Asterisk corriendo")
        return RealAMIClient(host, port, user, password)
    else:
        logger.info("Usando MockAMIClient para desarrollo")
        return MockAMIClient(host, port, user, password)
