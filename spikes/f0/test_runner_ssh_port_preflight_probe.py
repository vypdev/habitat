from __future__ import annotations

import errno
import pathlib
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import runner_ssh_port_preflight_probe as probe  # noqa: E402
from openssh_ha_runner_server_probe import _port_bind_failure_category  # noqa: E402


class PortBindFailureCategoryTests(unittest.TestCase):
    def test_errno_is_projected_to_a_fixed_category(self) -> None:
        cases = (
            (errno.EADDRINUSE, "temporary_ssh_port_in_use"),
            (errno.EADDRNOTAVAIL, "temporary_ssh_address_unavailable"),
            (errno.EACCES, "temporary_ssh_port_permission_denied"),
            (errno.EPERM, "temporary_ssh_port_permission_denied"),
            (errno.EIO, "temporary_ssh_port_bind_error"),
        )
        for error_number, expected in cases:
            with self.subTest(error_number=error_number):
                error = OSError(error_number, "private address and OS detail")
                self.assertEqual(_port_bind_failure_category(error), expected)
                self.assertNotIn("private address", _port_bind_failure_category(error))


class BindOnlyProbeTests(unittest.TestCase):
    def test_available_port_probe_binds_and_closes_without_listen(self) -> None:
        class FakeSocket:
            def __init__(self) -> None:
                self.calls: list[tuple[object, ...]] = []

            def setsockopt(self, *args: object) -> None:
                self.calls.append(("setsockopt", *args))

            def bind(self, address: tuple[str, int]) -> None:
                self.calls.append(("bind", *address))

            def close(self) -> None:
                self.calls.append(("close",))

        fake = FakeSocket()
        result = probe._probe_bind("192.0.2.2", 2223, lambda *_args: fake)
        self.assertEqual(result, "bind_available")
        self.assertEqual(fake.calls[-1], ("close",))
        self.assertFalse(any(call[0] == "listen" for call in fake.calls))

    def test_busy_port_returns_only_fixed_category_and_closes_socket(self) -> None:
        class BusySocket:
            def __init__(self) -> None:
                self.closed = False

            def setsockopt(self, *_args: object) -> None:
                pass

            def bind(self, _address: tuple[str, int]) -> None:
                raise OSError(errno.EADDRINUSE, "private process data")

            def close(self) -> None:
                self.closed = True

        fake = BusySocket()
        result = probe._probe_bind("192.0.2.2", 2222, lambda *_args: fake)
        self.assertEqual(result, "temporary_ssh_port_in_use")
        self.assertTrue(fake.closed)

    def test_report_contains_only_the_two_fixed_ports_and_no_addresses(self) -> None:
        with (
            mock.patch.object(probe, "_matched_runner_address", return_value="192.0.2.2"),
            mock.patch.object(probe, "_probe_bind", side_effect=("temporary_ssh_port_in_use", "bind_available")),
        ):
            result = probe.run_probe()
        self.assertEqual(result["ports"], {"2222": "temporary_ssh_port_in_use", "2223": "bind_available"})
        self.assertFalse(result["listeners_started"])
        self.assertFalse(result["remote_connections_attempted"])
        self.assertFalse(result["raw_addresses_retained"])
        self.assertNotIn("192.0.2.2", str(result))
