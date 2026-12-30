#!/bin/sh
set -eu

mkdir -p /run/f0/app/home /run/f0/app/codex /run/f0/app/tmp /run/f0/app/logs /run/f0/private
if [ -r /run/ssh/proxy-url ]; then
  proxy_url=$(cat /run/ssh/proxy-url)
  case "$proxy_url" in
    http://*:[0-9][0-9][0-9][0-9]) ;;
    *) exit 125 ;;
  esac
  exec /usr/bin/env -i \
    PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
    HOME=/run/f0/app/home \
    CODEX_HOME=/run/f0/app/codex \
    TMPDIR=/run/f0/app/tmp \
    LANG=C.UTF-8 \
    HTTP_PROXY="$proxy_url" \
    HTTPS_PROXY="$proxy_url" \
    NO_PROXY=localhost,127.0.0.1 \
    /usr/bin/python3 /usr/local/lib/habitat-f0/openssh_process_sandbox_launcher.py
fi
exec /usr/bin/env -i \
  PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
  HOME=/run/f0/app/home \
  CODEX_HOME=/run/f0/app/codex \
  TMPDIR=/run/f0/app/tmp \
  LANG=C.UTF-8 \
  /usr/bin/python3 /usr/local/lib/habitat-f0/openssh_process_sandbox_launcher.py
