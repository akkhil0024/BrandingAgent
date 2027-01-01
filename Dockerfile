FROM node:22-bookworm-slim AS ui
WORKDIR /build
COPY dashboard/ .
RUN npm install && npm run build
FROM python:3.11-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements*.txt ./
RUN pip install --no-cache-dir -r requirements-dashboard.txt && groupadd -g 10001 brand && useradd -u 10001 -g brand -M brand
COPY branding/ branding/
COPY sql/ sql/
COPY --from=ui /build/dist /app/static
USER 10001:10001
CMD ["python","-m","branding.deploy","api"]
