FROM python:3.15-trixie

RUN pip install pipenv

WORKDIR /app

COPY . ./

RUN pipenv sync --system

CMD ["sh", "/app/docker-entrypoint.sh"]
