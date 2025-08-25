FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1

WORKDIR /code

RUN pip install --no-cache-dir poetry

COPY pyproject.toml poetry.lock /code/

RUN poetry config virtualenvs.create false \
    && poetry install --no-root --no-interaction --no-ansi

COPY . /code/

CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
