# syntax=docker/dockerfile:1.7

FROM node:20-alpine

ENV NODE_ENV=production

WORKDIR /app

# Install production dependencies with BuildKit cache
COPY package*.json ./
RUN --mount=type=cache,target=/root/.npm \
    npm ci --omit=dev

# Copy engine source & OpenAPI spec
COPY --chown=node:node src/ ./src/
COPY --chown=node:node openapi.json ./

USER node

EXPOSE 3003

HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=3 \
    CMD node -e "fetch('http://127.0.0.1:' + (process.env.TELEGRAM_PORT || 3003) + '/api/health').then(r => process.exit(r.ok ? 0 : 1)).catch(() => process.exit(1))"

CMD ["node", "src/index.js"]
