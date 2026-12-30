#!/usr/bin/env python3
"""Check fixed runner SSH ports with local bind-only probes.

This never calls listen(), accepts no connections, and emits no interface
addresses or operating-system error messages.
"""
from __future__ import annotations

import json
import socket

from openssh_ha_runner_server_probe import (
    ProbeError,
    TARGET_HOST,
    _matched_runner_address,
    _port_bind_failure_category,
)


PORTS = (2222, 2223)


def _probe_bind(address: str, port: int, socket_factory=socket.socket) -> str:
    probe_socket = socket_factory(socket.AF_INET, socket.SOCK_STREAM)
    try:
        probe_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        probe_socket.bind((address, port))
    except OSError as error:
        return _port_bind_failure_category(error)
    finally:
        probe_socket.close()
    return "bind_available"


def run_probe() -> dict[str, object]:
    try:
        address = _matched_runner_address()
    except ProbeError as error:
        return {
            "probe": "local SSH port bind preflight",
            "target_host": TARGET_HOST,
            "result": "inconclusive",
            "failure_category": error.category,
            "listeners_started": False,
            "remote_connections_attempted": False,
            "raw_addresses_retained": False,
        }

    return {
        "probe": "local SSH port bind preflight",
        "target_host": TARGET_HOST,
        "result": "observed",
        "ports": {str(port): _probe_bind(address, port) for port in PORTS},
        "listeners_started": False,
        "remote_connections_attempted": False,
        "raw_addresses_retained": False,
    }


def main() -> int:
    print(json.dumps(run_probe(), separators=(",", ":"), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
