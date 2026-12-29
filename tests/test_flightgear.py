import errno
import socket
import unittest
from collections import deque
from pathlib import Path
from time import monotonic, sleep
from unittest.mock import Mock, patch
from xml.etree import ElementTree

from device import BarState, LiteStar, Sample
from flightgear import HOST, PORT, Connection, FlightGearReceiver, LocalProjection, parse_datagram
from guidance import Position


def packet(elapsed=1.0, *, longitude=-58.4):
    return f"-34.6,{longitude},1000,2,355,85,{elapsed}\n".encode("ascii")


class ProtocolTests(unittest.TestCase):
    def test_protocol_order_and_metric_conversion(self):
        protocol = Path(__file__).resolve().parents[1] / "litestar.xml"
        output = ElementTree.parse(protocol).find("generic/output")
        self.assertEqual(output.findtext("line_separator"), "newline")
        self.assertEqual(output.findtext("var_separator"), ",")
        self.assertEqual([chunk.findtext("node") for chunk in output.findall("chunk")], [
            "/position/latitude-deg", "/position/longitude-deg", "/position/altitude-ft",
            "/orientation/heading-deg", "/orientation/track-deg", "/velocities/groundspeed-kt",
            "/sim/time/elapsed-sec",
        ])
        self.assertTrue(all(chunk.findtext("type") == "double" for chunk in output.findall("chunk")))
        frame = parse_datagram(packet())
        self.assertEqual((frame.latitude, frame.longitude, frame.elapsed), (-34.6, -58.4, 1.0))
        self.assertEqual((frame.heading, frame.track), (2, 355))
        self.assertAlmostEqual(frame.altitude_m, 304.8)
        self.assertAlmostEqual(frame.speed_kmh, 157.42)

    def test_invalid_messages_are_rejected(self):
        for malformed in (
            b"", b"not a flightgear record", b"\xff", b"0,0,0,0,0,0",
            b"0,0,nan,0,0,0,1", b"0,0,0,0,inf,0,1", b"91,0,0,0,0,0,1",
            b"0,181,0,0,0,0,1", b"0,0,0,0,0,-1,1", b"0,0,0,0,0,1,-1",
            b"0,0,0,0,0,1e308,1", packet() + b" " * 256,
        ):
            with self.subTest(malformed=malformed):
                with self.assertRaises(ValueError):
                    parse_datagram(malformed)


class ProjectionTests(unittest.TestCase):
    def test_origin_and_wgs84_displacements_at_equator(self):
        plane = LocalProjection(0, 0)
        self.assertEqual(plane.project(0, 0), Position(0, 0))
        east = plane.project(0, 0.001)
        north = plane.project(0.001, 0)
        self.assertAlmostEqual(east.east, 111.31949, places=5)
        self.assertEqual(east.north, 0)
        self.assertEqual(north.east, 0)
        self.assertAlmostEqual(north.north, 110.57428, places=5)
        southwest = plane.project(-0.001, -0.001)
        self.assertLess(southwest.east, 0)
        self.assertLess(southwest.north, 0)

    def test_antimeridian_and_longitude_distance_at_high_latitude(self):
        crossing = LocalProjection(0, 179.999).project(0, -179.999)
        self.assertAlmostEqual(crossing.east, 222.63898, places=5)
        self.assertAlmostEqual(crossing.north, 0)
        self.assertAlmostEqual(LocalProjection(89, 0).project(89, 0.001).east, 1.94933, places=5)


class ReceiverTests(unittest.TestCase):
    def setUp(self):
        self.now = 10.0
        self.incoming = deque()
        self.endpoint = (HOST, 30001)
        self.other_endpoint = (HOST, 30002)
        transport = Mock()
        transport.getsockname.return_value = (HOST, PORT)
        transport.fileno.return_value = 3
        transport.recvfrom.side_effect = self.recvfrom
        transport.close.side_effect = lambda: setattr(transport.fileno, "return_value", -1)
        with patch("flightgear.socket.socket", return_value=transport) as create:
            self.receiver = FlightGearReceiver(clock=lambda: self.now)
        self.addCleanup(self.receiver.close)
        create.assert_called_once_with(socket.AF_INET, socket.SOCK_DGRAM)
        transport.bind.assert_called_once_with(("127.0.0.1", 5500))
        transport.setblocking.assert_called_once_with(False)

    def recvfrom(self, limit):
        if not self.incoming:
            raise BlockingIOError
        data, peer = self.incoming.popleft()
        return data[:limit], peer

    def enqueue(self, data, peer=None):
        self.incoming.append((data, peer or self.endpoint))

    def test_latest_valid_datagram_and_connection_lifecycle(self):
        self.assertIs(self.receiver.status, Connection.WAITING)
        self.enqueue(b"garbage")
        self.assertIsNone(self.receiver.poll())
        self.enqueue(packet(1.0))
        self.enqueue(packet(1.1, longitude=-58.401))
        self.enqueue(packet(1.05))
        frame = self.receiver.poll()
        self.assertEqual((frame.elapsed, frame.longitude), (1.1, -58.401))
        self.assertIs(self.receiver.status, Connection.CONNECTED)
        self.now += 1
        self.enqueue(packet(1.1))  # Duplicado
        self.enqueue(b"garbage")
        self.assertIs(self.receiver.poll(), frame)
        self.now += 1
        self.enqueue(packet(1.0))  # Fuera de orden
        self.assertIsNone(self.receiver.poll())
        self.assertIs(self.receiver.status, Connection.DISCONNECTED)
        self.enqueue(packet(3.2))
        self.assertEqual(self.receiver.poll().elapsed, 3.2)
        self.assertIs(self.receiver.status, Connection.CONNECTED)
        self.receiver.close()
        self.assertIsNone(self.receiver.poll())
        self.assertIs(self.receiver.status, Connection.DISCONNECTED)

    def test_new_sender_can_take_over_only_after_expiry(self):
        self.enqueue(packet(12.0))
        first = self.receiver.poll()
        self.now += 1
        self.enqueue(packet(0.1), self.other_endpoint)
        self.assertIs(self.receiver.poll(), first)
        self.now += 1
        self.enqueue(packet(1.1), self.other_endpoint)
        self.assertEqual(self.receiver.poll().elapsed, 1.1)

    def test_backlog_after_a_polling_gap_is_discarded(self):
        self.enqueue(packet(1.0))
        self.assertIsNotNone(self.receiver.poll())
        self.enqueue(packet(1.1))
        self.now += 3
        self.assertIsNone(self.receiver.poll())
        self.enqueue(packet(4.2))
        self.assertEqual(self.receiver.poll().elapsed, 4.2)


class LoopbackTests(unittest.TestCase):
    def test_receives_a_real_udp_datagram_on_loopback(self):
        try:
            receiver = FlightGearReceiver(port=0)
        except OSError as error:
            if error.errno in (errno.EACCES, errno.EPERM):
                self.skipTest(f"El entorno bloquea los sockets UDP locales: {error}")
            raise
        self.addCleanup(receiver.close)
        self.assertIsNone(receiver.poll())
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sender:
            sender.sendto(packet(), (HOST, receiver.port))
        deadline = monotonic() + 1
        while monotonic() < deadline:
            frame = receiver.poll()
            if frame is not None:
                self.assertEqual(frame, parse_datagram(packet()))
                self.assertIs(receiver.status, Connection.CONNECTED)
                return
            sleep(0.005)
        self.fail("El receptor no recibió el datagrama enviado por loopback.")


class LiveGuidanceTests(unittest.TestCase):
    def test_points_use_projected_position_and_loss_extinguishes_guidance(self):
        device = LiteStar()
        device.invalidate_sample()
        device.press_menu()
        device.select(-1)
        device.select(-1)  # Squeeze requiere A, B y C.
        device.press_enter()
        device.swath_advance()
        self.assertEqual(device.pending_point, "A")
        self.assertEqual(device.bar_state(), BarState(("NO DATA", "", "", "")))

        origin = parse_datagram(packet())
        plane = LocalProjection(origin.latitude, origin.longitude)
        coordinates = [(-34.6, -58.4), (-34.599, -58.4), (-34.599, -58.399)]
        for latitude, longitude in coordinates:
            position = plane.project(latitude, longitude)
            device.update_sample(Sample(position, heading=12, speed=157, track=0, altitude_m=304.8))
            device.swath_advance()
        self.assertEqual(device.line.a, plane.project(*coordinates[0]))
        self.assertEqual(device.line.b, plane.project(*coordinates[1]))
        self.assertEqual(device.plan.edge, 5)
        self.assertIsNone(device.pending_point)

        position = plane.project(*coordinates[1])
        device.update_sample(Sample(position, heading=12, speed=157, track=0, altitude_m=304.8))
        device.menu.settings.fields = ("GPS Alt", "Speed", "AcftHdg", "X-Track")
        self.assertEqual(device.bar_state().fields, ("305", "157", "012", "0.0"))
        self.assertTrue(device.bar_state().aligned)
        device.update_sample(Sample(position, heading=12, speed=157, track=20, altitude_m=304.8))
        self.assertLess(device.bar_state().lower, 0)
        device.toggle_spray()
        device.invalidate_sample()
        self.assertEqual(device.bar_state(), BarState(("NO DATA", "", "", "")))
        device.update_sample(Sample(plane.project(*coordinates[2]), heading=12, speed=157, track=0))
        self.assertEqual(device.area, 0)
        self.assertEqual(device.swath.number, 1)


if __name__ == "__main__":
    unittest.main()
