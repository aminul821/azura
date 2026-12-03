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

WORKDIR /app
COPY requirements.txt .
# Prefer IPv4 during builds: some cloud networks advertise IPv6 without a usable route.
RUN printf 'precedence ::ffff:0:0/96  100\n' >> /etc/gai.conf \
    && pip install --disable-pip-version-check --no-cache-dir --retries 10 --timeout 120 -r requirements.txt \
    && python -m nltk.downloader -d "${NLTK_DATA}" punkt punkt_tab \
    && chmod -R a+rX "${NLTK_DATA}"

COPY --chown=azura:azura . /app
USER azura

CMD ["python", "/app/main.py"]
