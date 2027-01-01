FROM python:3.12-slim
WORKDIR /lab
COPY requirements-backend.txt .
RUN python -m pip install --no-cache-dir -r requirements-backend.txt
COPY requirements-telemetry.txt .
RUN python -m pip install --no-cache-dir -r requirements-telemetry.txt
COPY alembic.ini .
COPY backend backend
COPY core core
COPY environments environments
COPY datasets datasets
USER 65534:65534
