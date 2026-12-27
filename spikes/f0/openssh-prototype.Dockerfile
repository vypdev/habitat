ARG CODEX_IMAGE=habitat-f0-codex-security:0.180.0-alpha.5.1-arm64
FROM ${CODEX_IMAGE} AS codex

FROM moby/buildkit@sha256:806a47f64ca083ba5729962932a9a5221cce2caf09948e20e671161835091f0c

RUN adduser -D -H -u 1000 -s /bin/sh core \
    && adduser -D -H -u 1001 -s /bin/sh agentworker \
    && mkdir -p /home/agentworker \
    && chown 1001:1001 /home/agentworker \
    && passwd -d agentworker

COPY --from=codex /usr/local/bin/node /usr/local/bin/node
COPY --from=codex /usr/local/lib/node_modules/@openai/codex /usr/local/lib/node_modules/@openai/codex
COPY --from=codex /usr/lib/libstdc++.so.6 /usr/lib/libstdc++.so.6
COPY --from=codex /usr/lib/libgcc_s.so.1 /usr/lib/libgcc_s.so.1
COPY --from=codex /usr/lib/libffi.so.8 /usr/lib/libffi.so.8
COPY --from=codex /usr/bin/python3.14 /usr/bin/python3.14
COPY --from=codex /usr/lib/libpython3.14.so.1.0 /usr/lib/libpython3.14.so.1.0
COPY --from=codex /usr/lib/python3.14 /usr/lib/python3.14
COPY spikes/f0/app_server_process_sandbox_probe.py /usr/local/lib/habitat-f0/app_server_process_sandbox_probe.py
COPY spikes/f0/mcp_landlock_launcher.py /usr/local/lib/habitat-f0/mcp_landlock_launcher.py
COPY spikes/f0/openssh_process_sandbox_launcher.py /usr/local/lib/habitat-f0/openssh_process_sandbox_launcher.py
COPY spikes/f0/openssh_app_server_launcher.sh /usr/local/bin/habitat-f0-sshd-launcher
COPY spikes/f0/restricted_connect_proxy.py /usr/local/lib/habitat-f0/restricted_connect_proxy.py

RUN chmod 0555 /usr/local/bin/habitat-f0-sshd-launcher \
    && chmod 0444 /usr/local/lib/habitat-f0/*.py \
    && ln -sf python3.14 /usr/bin/python3 \
    && ln -s ../lib/node_modules/@openai/codex/bin/codex.js /usr/local/bin/codex

ENV PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
