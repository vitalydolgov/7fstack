ARG BASE_IMAGE
FROM ${BASE_IMAGE}

RUN apt-get update \
 && apt-get install -y --no-install-recommends git curl ca-certificates bash \
 && rm -rf /var/lib/apt/lists/* \
 && curl -fsSL https://x.ai/cli/install.sh -o /tmp/grok-install.sh \
 && bash /tmp/grok-install.sh \
 && rm -f /tmp/grok-install.sh \
 && chmod 0755 /root /root/.grok /root/.grok/bin \
 && ln -sf /root/.grok/bin/grok /usr/local/bin/grok \
 && ln -sf /root/.grok/bin/agent /usr/local/bin/agent

RUN printf 'set -a\n. /opt/bashenv\nset +a\n' > /opt/bashenv-init && chmod 0755 /opt/bashenv-init
ENV BASH_ENV=/opt/bashenv-init
RUN mkdir -p /opt/grok && chmod 0777 /opt/grok
ENV GROK_HOME=/opt/grok

WORKDIR /workspace
CMD ["bash"]
