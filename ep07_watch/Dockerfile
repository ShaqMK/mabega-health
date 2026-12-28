# The checks of Episodes 2 to 5, and OpenTelemetry's Python tools
FROM python:3.12-slim-trixie
COPY requirements.txt /tmp/r1.txt
COPY ep07_watch/requirements.txt /tmp/r2.txt
RUN pip install -q --no-cache-dir -r /tmp/r1.txt -r /tmp/r2.txt
ENV MABEGA_DATA=/work/data DBT_SEND_ANONYMOUS_USAGE_STATS=false PYTHONDONTWRITEBYTECODE=1 PROMETHEUS=http://prometheus:9090 OTEL_EXPORTER_OTLP_ENDPOINT=http://collector:4318 SIGNALS=/signals
CMD ["sleep", "infinity"]
