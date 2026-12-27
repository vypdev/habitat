#!/bin/sh
set -eu

mkdir -p /run/f0/app/home /run/f0/app/codex /run/f0/app/tmp /run/f0/app/logs /run/f0/private
exec /usr/bin/env -i \
  PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
  HOME=/run/f0/app/home \
  CODEX_HOME=/run/f0/app/codex \
  TMPDIR=/run/f0/app/tmp \
  LANG=C.UTF-8 \
  /usr/bin/python3 /usr/local/lib/habitat-f0/openssh_process_sandbox_launcher.py
