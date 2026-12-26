FROM node:24-alpine AS frontend-build
WORKDIR /build
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --uid 10001 --create-home nexapay
COPY backend ./backend
COPY data/messy_grc.db ./data/messy_grc.db
COPY data/policies ./data/policies
COPY --from=frontend-build /build/dist ./frontend/dist
RUN mkdir /app/runtime && chown nexapay:nexapay /app/runtime && chmod -R a-w /app/data
USER nexapay
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --retries=3 CMD python -m backend.monitor --once --url http://127.0.0.1:8000/api/ready
CMD ["sh","-c","exec uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8000} --no-access-log"]
