#!/usr/bin/env python3
"""No-model App Server probe with an experimental Bubblewrap MCP child."""
from __future__ import annotations

from app_server_mcp_landlock_probe import SyntheticControlEndpoints
from app_server_mcp_probe import main as app_server_mcp_probe


def main() -> int:
    controls = SyntheticControlEndpoints()
    try:
        return app_server_mcp_probe(
            bwrap=True,
            control_endpoints=controls,
            model_name=None,
        )
    finally:
        controls.close()


if __name__ == "__main__":
    raise SystemExit(main())
