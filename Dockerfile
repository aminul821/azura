FROM denoland/deno:bin-2.9.7 AS deno

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    NLTK_DATA=/usr/share/nltk_data

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates ffmpeg \
    && update-ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 10001 azura \
    && mkdir -p /state \
    && chown azura:azura /state

COPY --from=deno /deno /usr/local/bin/deno

WORKDIR /app
COPY requirements.txt .
# Prefer IPv4 and TLS 1.2 during builds: some cloud networks advertise an
# unusable IPv6 route and interrupt Python TLS 1.3 handshakes to PyPI.
RUN printf 'precedence ::ffff:0:0/96  100\n' >> /etc/gai.conf \
    && printf '%s\n' \
        'openssl_conf = openssl_init' \
        '' \
        '[openssl_init]' \
        'ssl_conf = ssl_sect' \
        '' \
        '[ssl_sect]' \
        'system_default = system_default_sect' \
        '' \
        '[system_default_sect]' \
        'MinProtocol = TLSv1.2' \
        'MaxProtocol = TLSv1.2' > /tmp/openssl-tls12.cnf \
    && export OPENSSL_CONF=/tmp/openssl-tls12.cnf \
    && pip install --disable-pip-version-check --no-cache-dir --retries 10 --timeout 120 -r requirements.txt \
    && python -m nltk.downloader -d "${NLTK_DATA}" punkt punkt_tab \
    && chmod -R a+rX "${NLTK_DATA}" \
    && rm -f /tmp/openssl-tls12.cnf

COPY --chown=azura:azura . /app
USER azura

CMD ["python", "/app/main.py"]
