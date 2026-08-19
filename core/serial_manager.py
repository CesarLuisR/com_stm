"""
Módulo de Gestión de Comunicación Serial (Real y Virtual) con Detección Robusta.
"""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
import threading
import time
from typing import Callable, List, Optional, Union
import serial
import serial.tools.list_ports
import sys


class SerialStatus(str, Enum):
    OK = "OK"
    NO_RESPONSE = "NO_RESPONSE"
    PORT_ERROR = "PORT_ERROR"
    TIMEOUT = "TIMEOUT"
    CONNECTED = "CONNECTED"
    DISCONNECTED = "DISCONNECTED"


@dataclass
class TransactionRecord:
    id: int
    timestamp: datetime
    direction: str  # 'TX', 'RX', 'SYSTEM'
    raw_bytes: bytes
    status: SerialStatus
    latency_ms: float = 0.0

    @property
    def hex_str(self) -> str:
        return self.raw_bytes.hex(" ").upper() if self.raw_bytes else ""

    @property
    def text_repr(self) -> str:
        try:
            return self.raw_bytes.decode("utf-8", errors="replace")
        except Exception:
            return str(self.raw_bytes)

    @property
    def time_str(self) -> str:
        return self.timestamp.strftime("%H:%M:%S.%f")[:-3]


class VirtualResponderMode(Enum):
    ECHO = "ECHO"
    ACK = "ACK"
    NO_RESPONSE = "NO_RESPONSE"
    CUSTOM = "CUSTOM"


class VirtualSerialTransport:
    """
    Simulador de puerto serial en memoria para pruebas automatizadas y demos.
    """

    def __init__(
        self,
        mode: VirtualResponderMode = VirtualResponderMode.ECHO,
        response_delay: float = 0.01,
        custom_responder: Optional[Callable[[bytes], bytes]] = None,
    ) -> None:
        self.is_open: bool = False
        self.mode = mode
        self.response_delay = response_delay
        self.custom_responder = custom_responder
        self.tx_buffer: bytearray = bytearray()
        self.rx_buffer: bytearray = bytearray()
        self.last_sent: bytes = b""

    def open(self) -> None:
        self.is_open = True
        self.tx_buffer.clear()
        self.rx_buffer.clear()

    def close(self) -> None:
        self.is_open = False

    def write(self, data: bytes) -> int:
        if not self.is_open:
            raise serial.SerialException("Puerto virtual cerrado")

        self.last_sent = data
        self.tx_buffer.extend(data)

        if self.mode == VirtualResponderMode.ECHO:
            self.rx_buffer.extend(data)
        elif self.mode == VirtualResponderMode.ACK:
            self.rx_buffer.extend(b"ACK\r\n")
        elif self.mode == VirtualResponderMode.CUSTOM and self.custom_responder:
            resp = self.custom_responder(data)
            if resp:
                self.rx_buffer.extend(resp)
        elif self.mode == VirtualResponderMode.NO_RESPONSE:
            pass

        return len(data)

    def read_all(self, timeout: float = 0.5) -> bytes:
        if not self.is_open:
            raise serial.SerialException("Puerto virtual cerrado")

        if self.response_delay > 0:
            time.sleep(min(self.response_delay, timeout))

        res = bytes(self.rx_buffer)
        self.rx_buffer.clear()
        return res


class SerialManager:
    """
    Gestor de comunicación serial con escaneo multi-método (pyserial, registro, sondeo directo).
    """

    def __init__(self) -> None:
        self._port: Optional[Union[serial.Serial, VirtualSerialTransport]] = None
        self._is_virtual: bool = False
        self._port_name: str = ""
        self._baudrate: int = 115200
        self._timeout: float = 0.5
        self._lock = threading.Lock()
        self._transaction_count: int = 0
        self._history: List[TransactionRecord] = []
        self._listeners: List[Callable[[TransactionRecord], None]] = []

    def add_listener(self, listener: Callable[[TransactionRecord], None]) -> None:
        if listener not in self._listeners:
            self._listeners.append(listener)

    def remove_listener(self, listener: Callable[[TransactionRecord], None]) -> None:
        if listener in self._listeners:
            self._listeners.remove(listener)

    def _notify(self, record: TransactionRecord) -> None:
        self._history.append(record)
        for listener in list(self._listeners):
            try:
                listener(record)
            except Exception:
                pass

    @staticmethod
    def list_available_ports() -> List[dict]:
        """
        Escanea puertos COM usando múltiples métodos:
        1. PySerial comports
        2. Registro de Windows (HARDWARE\\DEVICEMAP\\SERIALCOMM)
        3. Sondeo directo de COM1-COM32
        """
        found_ports = {}

        # Método 1: PySerial
        try:
            for p in serial.tools.list_ports.comports():
                dev = p.device
                if dev:
                    found_ports[dev] = {
                        "device": dev,
                        "description": p.description or dev,
                        "hwid": p.hwid or "",
                    }
        except Exception:
            pass

        # Método 2: Registro de Windows (si estamos en Windows)
        if sys.platform.startswith("win"):
            try:
                import winreg
                key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DEVICEMAP\SERIALCOMM")
                for i in range(128):
                    try:
                        val_name, val_data, _ = winreg.EnumValue(key, i)
                        if val_data and val_data not in found_ports:
                            found_ports[val_data] = {
                                "device": val_data,
                                "description": f"Puerto Serial ({val_name})",
                                "hwid": val_name,
                            }
                    except OSError:
                        break
                winreg.CloseKey(key)
            except Exception:
                pass

        # Método 3: Sondeo de puertos disponibles directamente
        if not found_ports and sys.platform.startswith("win"):
            for i in range(1, 16):
                p_name = f"COM{i}"
                if p_name in found_ports:
                    continue
                try:
                    s = serial.Serial(p_name)
                    s.close()
                    found_ports[p_name] = {
                        "device": p_name,
                        "description": f"Puerto COM activo ({p_name})",
                        "hwid": "",
                    }
                except serial.SerialException as e:
                    msg = str(e)
                    if "PermissionError" in msg or "Access is denied" in msg or "Acceso denegado" in msg:
                        found_ports[p_name] = {
                            "device": p_name,
                            "description": f"Puerto COM en uso ({p_name})",
                            "hwid": "IN_USE",
                        }
                except Exception:
                    pass

        return list(found_ports.values())

    def connect_real(self, port: str, baudrate: int = 115200, timeout: float = 0.5) -> bool:
        """Abre un puerto COM físico."""
        # Limpiar nombre del puerto
        clean_port = port.strip().split(" ")[0].upper()
        if not clean_port.startswith("COM") and not clean_port.startswith("/dev/"):
            if clean_port.isdigit():
                clean_port = f"COM{clean_port}"

        with self._lock:
            self.disconnect()
            try:
                ser = serial.Serial(
                    port=clean_port,
                    baudrate=baudrate,
                    bytesize=serial.EIGHTBITS,
                    parity=serial.PARITY_NONE,
                    stopbits=serial.STOPBITS_ONE,
                    timeout=timeout,
                )
                self._port = ser
                self._is_virtual = False
                self._port_name = clean_port
                self._baudrate = baudrate
                self._timeout = timeout

                self._transaction_count += 1
                rec = TransactionRecord(
                    id=self._transaction_count,
                    timestamp=datetime.now(),
                    direction="SYSTEM",
                    raw_bytes=f"Conectado exitosamente a {clean_port} @ {baudrate} baud".encode("utf-8"),
                    status=SerialStatus.CONNECTED,
                )
                self._notify(rec)
                return True
            except Exception as e:
                self._transaction_count += 1
                rec = TransactionRecord(
                    id=self._transaction_count,
                    timestamp=datetime.now(),
                    direction="SYSTEM",
                    raw_bytes=f"Fallo al abrir {clean_port}: {str(e)}".encode("utf-8"),
                    status=SerialStatus.PORT_ERROR,
                )
                self._notify(rec)
                return False

    def connect_virtual(
        self,
        name: str = "COM-VIRTUAL",
        mode: VirtualResponderMode = VirtualResponderMode.ECHO,
        response_delay: float = 0.01,
        custom_responder: Optional[Callable[[bytes], bytes]] = None,
    ) -> bool:
        """Abre un puerto simulado en memoria."""
        with self._lock:
            self.disconnect()
            v_port = VirtualSerialTransport(
                mode=mode,
                response_delay=response_delay,
                custom_responder=custom_responder,
            )
            v_port.open()
            self._port = v_port
            self._is_virtual = True
            self._port_name = name

            self._transaction_count += 1
            rec = TransactionRecord(
                id=self._transaction_count,
                timestamp=datetime.now(),
                direction="SYSTEM",
                raw_bytes=f"Simulador virtual activo: {name} (Modo: {mode.value})".encode("utf-8"),
                status=SerialStatus.CONNECTED,
            )
            self._notify(rec)
            return True

    def disconnect(self) -> None:
        """Cierra el puerto actual."""
        if self._port is not None:
            try:
                self._port.close()
            except Exception:
                pass
            old_name = self._port_name
            self._port = None
            self._is_virtual = False
            self._port_name = ""

            self._transaction_count += 1
            rec = TransactionRecord(
                id=self._transaction_count,
                timestamp=datetime.now(),
                direction="SYSTEM",
                raw_bytes=f"Puerto {old_name} desconectado".encode("utf-8"),
                status=SerialStatus.DISCONNECTED,
            )
            self._notify(rec)

    @property
    def is_connected(self) -> bool:
        if self._port is None:
            return False
        return getattr(self._port, "is_open", False)

    @property
    def port_name(self) -> str:
        return self._port_name

    @property
    def is_virtual(self) -> bool:
        return self._is_virtual

    def send_raw(
        self, data: Union[bytes, str], timeout: Optional[float] = None
    ) -> tuple[TransactionRecord, Optional[TransactionRecord]]:
        """Envía datos crudos por el puerto COM."""
        if isinstance(data, str):
            tx_bytes = data.encode("utf-8")
        else:
            tx_bytes = bytes(data)

        eff_timeout = timeout if timeout is not None else self._timeout

        with self._lock:
            if not self.is_connected or self._port is None:
                self._transaction_count += 1
                err_rec = TransactionRecord(
                    id=self._transaction_count,
                    timestamp=datetime.now(),
                    direction="TX",
                    raw_bytes=tx_bytes,
                    status=SerialStatus.PORT_ERROR,
                )
                self._notify(err_rec)
                return err_rec, None

            t_start = time.perf_counter()
            try:
                self._port.write(tx_bytes)
                if hasattr(self._port, "flush"):
                    self._port.flush()
                self._transaction_count += 1
                tx_rec = TransactionRecord(
                    id=self._transaction_count,
                    timestamp=datetime.now(),
                    direction="TX",
                    raw_bytes=tx_bytes,
                    status=SerialStatus.OK,
                )
                self._notify(tx_rec)
            except Exception:
                self._transaction_count += 1
                tx_rec = TransactionRecord(
                    id=self._transaction_count,
                    timestamp=datetime.now(),
                    direction="TX",
                    raw_bytes=tx_bytes,
                    status=SerialStatus.PORT_ERROR,
                )
                self._notify(tx_rec)
                return tx_rec, None

            rx_bytes = b""
            try:
                if self._is_virtual and isinstance(self._port, VirtualSerialTransport):
                    rx_bytes = self._port.read_all(timeout=eff_timeout)
                elif isinstance(self._port, serial.Serial):
                    deadline = time.perf_counter() + eff_timeout
                    while time.perf_counter() < deadline:
                        in_waiting = self._port.in_waiting
                        if in_waiting > 0:
                            chunk = self._port.read(in_waiting)
                            rx_bytes += chunk
                            time.sleep(0.01)
                            if self._port.in_waiting == 0:
                                break
                        else:
                            time.sleep(0.01)
            except Exception:
                elapsed_ms = (time.perf_counter() - t_start) * 1000
                self._transaction_count += 1
                rx_rec = TransactionRecord(
                    id=self._transaction_count,
                    timestamp=datetime.now(),
                    direction="RX",
                    raw_bytes=b"",
                    status=SerialStatus.PORT_ERROR,
                    latency_ms=elapsed_ms,
                )
                self._notify(rx_rec)
                return tx_rec, rx_rec

            elapsed_ms = (time.perf_counter() - t_start) * 1000
            self._transaction_count += 1

            if len(rx_bytes) > 0:
                rx_rec = TransactionRecord(
                    id=self._transaction_count,
                    timestamp=datetime.now(),
                    direction="RX",
                    raw_bytes=rx_bytes,
                    status=SerialStatus.OK,
                    latency_ms=elapsed_ms,
                )
            else:
                rx_rec = TransactionRecord(
                    id=self._transaction_count,
                    timestamp=datetime.now(),
                    direction="RX",
                    raw_bytes=b"",
                    status=SerialStatus.NO_RESPONSE,
                    latency_ms=elapsed_ms,
                )

            self._notify(rx_rec)
            return tx_rec, rx_rec

    @property
    def history(self) -> List[TransactionRecord]:
        return list(self._history)

    def clear_history(self) -> None:
        self._history.clear()
