#!/bin/sh
set -eu

mkdir -p /run/f0/home /run/f0/codex /run/f0/tmp /run/f0/logs
exec /usr/bin/env -i \
  PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
  HOME=/run/f0/home \
  CODEX_HOME=/run/f0/codex \
  TMPDIR=/run/f0/tmp \
  LANG=C.UTF-8 \
  /usr/local/bin/codex app-server --disable shell_tool --stdio --log-dir /run/f0/logs
