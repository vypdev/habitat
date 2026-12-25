#!/usr/bin/env python3
"""F0 disposable npm registry proxy; only registry.npmjs.org:443 is allowed."""
from __future__ import annotations

from restricted_connect_proxy import Handler, Server


ALLOWED_HOSTS = frozenset({"registry.npmjs.org"})


def main() -> int:
    with Server(("0.0.0.0", 3128), Handler) as server:
        server.allowed_hosts = ALLOWED_HOSTS
        server.serve_forever(poll_interval=0.25)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
