# Online deployment: one container serves the TexEye AI API and the built web app.
# Stage 1: build the web app.
FROM node:20-slim AS web
WORKDIR /src
COPY package.json package-lock.json ./
COPY shared ./shared
COPY web ./web
COPY mobile/package.json ./mobile/package.json
RUN npm ci --workspace web --include-workspace-root=false --no-audit --no-fund
RUN npm run build -w web

# Stage 2: Python API.
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 TEXEYE_WEB_DIST=/app/web
WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend ./
COPY --from=web /src/web/dist /app/web
RUN chmod +x start.sh
EXPOSE 8000
CMD ["./start.sh"]
