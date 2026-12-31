"""Selección de transporte y reintentos sin bloquear el bucle de Tk."""
from time import monotonic

from flightgear import Connection, FlightGearReceiver
from fsx import FSXReceiver

ADAPTERS = {"FlightGear": FlightGearReceiver, "FSX Steam": FSXReceiver}


class TelemetryInput:
    def __init__(self):
        self.source = "Manual"
        self.receiver = None
        self.retry_at = 0
        self.error = ""

    def select(self, source):
        if source != self.source:
            self.close()
            self.source = source
            self.retry_at = 0
            self.error = ""

    @property
    def status(self):
        if self.receiver:
            return self.receiver.status
        return Connection.DISCONNECTED if self.error else Connection.WAITING

    def poll(self):
        if self.source == "Manual" or monotonic() < self.retry_at:
            return None
        try:
            if self.receiver is None:
                self.receiver = ADAPTERS[self.source]()
            self.error = ""
            return self.receiver.poll()
        except OSError as error:
            self.close()
            self.error = str(error)
            self.retry_at = monotonic() + 2
            return None

    def close(self):
        if self.receiver:
            self.receiver.close()
            self.receiver = None
