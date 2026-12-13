FROM python:3.15-trixie

RUN pip install pipenv

WORKDIR /app

COPY . ./

RUN pipenv sync --system

ENV DJANGO_EXTRA_CONFIG_FILE=/app/deployment/production.yaml

CMD ["sh", "/app/docker-entrypoint.sh"]
