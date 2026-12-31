"""Cliente SimConnect FSX Acceleration/XPACK de 32 bits."""
import ctypes as c
import os
from pathlib import Path
import struct
from time import monotonic

from flightgear import STALE_AFTER, Connection, telemetry_from_values

FIELDS = (
    (b"PLANE LATITUDE", b"degrees"),
    (b"PLANE LONGITUDE", b"degrees"),
    (b"PLANE ALTITUDE", b"feet"),
    (b"PLANE HEADING DEGREES TRUE", b"degrees"),
    (b"GPS GROUND TRUE TRACK", b"degrees"),
    (b"GROUND VELOCITY", b"knots"),
)
DWORD = c.c_uint32
HANDLE = c.c_void_p
SIGNATURES = {
    "Open": [c.POINTER(HANDLE), c.c_char_p, HANDLE, DWORD, HANDLE, DWORD],
    "Close": [HANDLE],
    "AddToDataDefinition": [HANDLE, DWORD, c.c_char_p, c.c_char_p, DWORD, c.c_float, DWORD],
    "RequestDataOnSimObject": [HANDLE] + [DWORD] * 8,
    "GetNextDispatch": [HANDLE, c.POINTER(HANDLE), c.POINTER(DWORD)],
}


def load_client():
    if os.name != "nt" or c.sizeof(HANDLE) != 4:
        raise OSError("FSX Steam requiere Python x86 en Windows.")
    store = Path(os.environ["SystemRoot"]) / "WinSxS"
    dll = next(store.glob("x86_microsoft.flightsimulator.simconnect_67c7c14424d61b5b_10.0.61259.0_*/SimConnect.dll"), None)
    if dll is None:
        raise OSError("Falta SimConnect FSX-XPACK. Ejecutá instalar_windows.bat.")
    client = c.WinDLL(str(dll))
    for name, arguments in SIGNATURES.items():
        function = getattr(client, "SimConnect_" + name)
        function.argtypes = arguments
        function.restype = c.c_int32
    return client


def check(result):
    if result < 0:
        raise OSError(f"SimConnect HRESULT 0x{result & 0xffffffff:08X}")


class FSXReceiver:
    def __init__(self):
        self.client = load_client()
        self.handle = HANDLE()
        check(self.client.SimConnect_Open(c.byref(self.handle), b"LiteStar", None, 0, None, 0))
        try:
            for name, units in FIELDS:
                # SIMCONNECT_DATATYPE_FLOAT64 = 4
                check(self.client.SimConnect_AddToDataDefinition(self.handle, 1, name, units, 4, 0, 0xffffffff))
            self.request()
        except OSError:
            self.close()
            raise
        self.received = monotonic()
        self.latest = None

    def request(self):
        # Request 1, definition 1, user aircraft 0, period ONCE.
        check(self.client.SimConnect_RequestDataOnSimObject(self.handle, 1, 1, 0, 1, 0, 0, 0, 0))

    @property
    def status(self):
        if monotonic() - self.received >= STALE_AFTER:
            return Connection.DISCONNECTED
        return Connection.CONNECTED if self.latest else Connection.WAITING

    def poll(self):
        if self.status is Connection.DISCONNECTED:
            raise OSError("Sin telemetría de FSX")
        pointer, size = HANDLE(), DWORD()
        for _ in range(32):
            result = self.client.SimConnect_GetNextDispatch(self.handle, c.byref(pointer), c.byref(size))
            if result == -2147467259:  # E_FAIL cuando la cola está vacía
                break
            check(result)
            data = c.string_at(pointer, size.value)
            if len(data) < 12:
                raise OSError("Cabecera SimConnect incompleta")
            kind = struct.unpack_from("<I", data, 8)[0]
            if kind in (1, 3):  # EXCEPTION, QUIT
                raise OSError("FSX informó una excepción o cerró la conexión")
            if kind == 8:  # SIMCONNECT_RECV_SIMOBJECT_DATA
                if len(data) < 40 + 8 * len(FIELDS):
                    raise OSError("Registro SimConnect incompleto")
                request, _, definition, _, _, _, count = struct.unpack_from("<7I", data, 12)
                if (request, definition, count) != (1, 1, len(FIELDS)):
                    raise OSError("Definición SimConnect inesperada")
                now = monotonic()
                try:
                    self.latest = telemetry_from_values(*struct.unpack_from("<6d", data, 40), now)
                    self.received = now
                except ValueError:
                    self.latest = None
                self.request()
                break
        return self.latest

    def close(self):
        if self.handle:
            self.client.SimConnect_Close(self.handle)
            self.handle = HANDLE()


if __name__ == "__main__":
    try:
        load_client()
    except (OSError, AttributeError) as error:
        raise SystemExit(str(error))
    print("SimConnect FSX-XPACK x86 disponible.")
