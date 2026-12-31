"""Recepción UDP de FlightGear y proyección local, sin Tkinter."""

import socket
from dataclasses import dataclass
from enum import Enum
from math import cos, isfinite, radians, sin, sqrt
from time import monotonic

from guidance import METERS_PER_FOOT, Position

HOST = "127.0.0.1"
PORT = 5500
STALE_AFTER = 2.0
MAX_DATAGRAM_SIZE = 256
MAX_PACKETS_PER_POLL = 64
KILOMETERS_PER_NAUTICAL_MILE = 1.852
WGS84_RADIUS = 6378137.0
WGS84_FLATTENING = 1 / 298.257223563
WGS84_ECCENTRICITY_SQUARED = WGS84_FLATTENING * (2 - WGS84_FLATTENING)


class Connection(Enum):
    WAITING = "Esperando datos"
    CONNECTED = "Conectado"
    DISCONNECTED = "Desconectado"


@dataclass(frozen=True)
class Telemetry:
    latitude: float
    longitude: float
    altitude_m: float
    heading: float
    track: float
    speed_kmh: float
    elapsed: float


def parse_datagram(datagram: bytes) -> Telemetry:
    if len(datagram) > MAX_DATAGRAM_SIZE:
        raise ValueError("Datagrama demasiado largo.")
    fields = datagram.decode("ascii").strip().split(",")
    if len(fields) != 7:
        raise ValueError("Cantidad de campos incorrecta.")
    return telemetry_from_values(*map(float, fields))


def telemetry_from_values(latitude, longitude, altitude_ft, heading, track, speed_kt, elapsed):
    if not all(map(isfinite, (latitude, longitude, altitude_ft, heading, track, speed_kt, elapsed))):
        raise ValueError("La telemetría contiene un valor no finito.")
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180 and speed_kt >= 0 and elapsed >= 0):
        raise ValueError("La telemetría contiene un valor fuera de rango.")

    speed_kmh = speed_kt * KILOMETERS_PER_NAUTICAL_MILE
    if not isfinite(speed_kmh):
        raise ValueError("La velocidad convertida está fuera de rango.")
    return Telemetry(latitude, longitude, altitude_ft * METERS_PER_FOOT, heading % 360, track % 360,
                     speed_kmh, elapsed)


def _surface_xyz(latitude: float, longitude: float) -> tuple[float, float, float]:
    """Cartesianas ECEF de un punto sobre el elipsoide WGS84."""
    sin_latitude = sin(latitude)
    normal_radius = WGS84_RADIUS / sqrt(1 - WGS84_ECCENTRICITY_SQUARED * sin_latitude ** 2)
    horizontal = normal_radius * cos(latitude)
    return (
        horizontal * cos(longitude),
        horizontal * sin(longitude),
        normal_radius * (1 - WGS84_ECCENTRICITY_SQUARED) * sin_latitude,
    )


class LocalProjection:
    def __init__(self, latitude: float, longitude: float):
        lat = radians(latitude)
        lon = radians(longitude)
        self._origin = _surface_xyz(lat, lon)
        self._east = (-sin(lon), cos(lon), 0.0)
        self._north = (-sin(lat) * cos(lon), -sin(lat) * sin(lon), cos(lat))

    def project(self, latitude: float, longitude: float) -> Position:
        point = _surface_xyz(radians(latitude), radians(longitude))
        delta = tuple(value - origin for value, origin in zip(point, self._origin))
        return Position(
            east=sum(axis * displacement for axis, displacement in zip(self._east, delta)),
            north=sum(axis * displacement for axis, displacement in zip(self._north, delta)),
        )


class FlightGearReceiver:
    def __init__(self, port: int = PORT, *, clock=monotonic):
        self._clock = clock
        self._latest: Telemetry | None = None
        self._peer: tuple[str, int] | None = None
        self._received_at: float | None = None
        self._last_poll = clock()
        self._discarding_backlog = False
        self._socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            self._socket.bind((HOST, port))
            self._socket.setblocking(False)
            self.port = self._socket.getsockname()[1]
        except OSError:
            self._socket.close()
            raise

    @property
    def status(self) -> Connection:
        if self._socket.fileno() == -1:
            return Connection.DISCONNECTED
        if self._received_at is None:
            return Connection.WAITING
        if self._clock() - self._received_at >= STALE_AFTER:
            return Connection.DISCONNECTED
        return Connection.CONNECTED

    def poll(self) -> Telemetry | None:
        """Leer sin bloquear y devolver solo la última muestra todavía vigente."""
        if self._socket.fileno() == -1:
            return None
        now = self._clock()
        if now - self._last_poll >= STALE_AFTER:
            # Tras una pausa del receptor, la cola puede contener posiciones antiguas.
            self._discarding_backlog = True
        self._last_poll = now
        for _ in range(MAX_PACKETS_PER_POLL):
            try:
                data, peer = self._socket.recvfrom(MAX_DATAGRAM_SIZE + 1)
            except BlockingIOError:
                self._discarding_backlog = False
                break
            if self._discarding_backlog:
                continue
            try:
                frame = parse_datagram(data)
            except ValueError:
                continue
            if peer == self._peer and self._latest is not None:
                if frame.elapsed <= self._latest.elapsed:
                    continue
            elif self.status is Connection.CONNECTED:
                # Conservar el emisor de la sesión hasta que deje de enviar datos.
                continue
            self._latest = frame
            self._peer = peer
            self._received_at = self._clock()
        return self._latest if self.status is Connection.CONNECTED else None

    def close(self) -> None:
        self._socket.close()
