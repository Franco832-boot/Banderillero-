import ctypes
import struct
import unittest
from unittest.mock import Mock, patch

from flightgear import Connection
from fsx import FIELDS, FSXReceiver
from telemetry import TelemetryInput


class FSXTests(unittest.TestCase):
    def test_native_message_and_timeout(self):
        # Layout packed de SIMCONNECT_RECV_SIMOBJECT_DATA del SDK de FSX.
        size = 40 + 8 * len(FIELDS)
        packet = ctypes.create_string_buffer(struct.pack(
            "<10I6d", size, 0, 8, 1, 0, 1, 0, 1, 1, 6,
            -34, -58, 1000, 350, 5, 100,
        ))

        def dispatch(handle, address, length):
            address._obj.value = ctypes.addressof(packet)
            length._obj.value = size
            return 0

        client = Mock()
        client.SimConnect_Open.return_value = 0
        client.SimConnect_AddToDataDefinition.return_value = 0
        client.SimConnect_RequestDataOnSimObject.return_value = 0
        client.SimConnect_GetNextDispatch.side_effect = dispatch
        with patch("fsx.load_client", return_value=client), patch("fsx.monotonic") as clock:
            clock.return_value = 10
            receiver = FSXReceiver()
            self.assertEqual(receiver.status, Connection.WAITING)
            frame = receiver.poll()
            self.assertEqual((frame.latitude, frame.heading, frame.track), (-34, 350, 5))
            self.assertAlmostEqual(frame.altitude_m, 304.8)
            self.assertAlmostEqual(frame.speed_kmh, 185.2)
            clock.return_value = 12
            self.assertEqual(receiver.status, Connection.DISCONNECTED)
            with self.assertRaises(OSError):
                receiver.poll()

    def test_failed_connection_retries_and_switch_closes(self):
        manager = TelemetryInput()
        adapter = Mock()
        factory = Mock(side_effect=[OSError("FSX cerrado"), adapter])
        with patch.dict("telemetry.ADAPTERS", {"FSX Steam": factory}), patch("telemetry.monotonic") as clock:
            clock.return_value = 10
            manager.select("FSX Steam")
            self.assertIsNone(manager.poll())
            self.assertEqual(manager.status, Connection.DISCONNECTED)
            self.assertIsNone(manager.poll())
            factory.assert_called_once()
            clock.return_value = 12
            self.assertIs(manager.poll(), adapter.poll.return_value)
            manager.select("Manual")
            adapter.close.assert_called_once()
            self.assertIsNone(manager.poll())
