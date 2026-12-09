FROM ghcr.io/home-assistant/base:latest

RUN apk add --no-cache python3 py3-pip poppler-utils tzdata

COPY requirements.txt /tmp/requirements.txt
RUN pip3 install --no-cache-dir --break-system-packages -r /tmp/requirements.txt

COPY src /app/src
COPY run.sh /run.sh
RUN chmod a+x /run.sh

ENV PYTHONPATH=/app/src PYTHONUNBUFFERED=1

LABEL \
  io.hass.version="0.2.0" \
  io.hass.type="app" \
  io.hass.arch="aarch64|amd64"

CMD [ "/run.sh" ]
