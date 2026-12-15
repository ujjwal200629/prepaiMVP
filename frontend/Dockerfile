# syntax=docker/dockerfile:1

FROM node:22-slim AS prod-deps

WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --omit=dev --ignore-scripts && npm cache clean --force


FROM node:22-slim AS builder

WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --ignore-scripts

COPY next.config.ts tsconfig.json postcss.config.mjs next-env.d.ts ./
COPY src ./src

ARG BACKEND_INTERNAL_URL=http://backend:8000
ARG BUILD_NODE_OPTIONS=--max-old-space-size=1536
ENV BACKEND_INTERNAL_URL=${BACKEND_INTERNAL_URL} \
    NODE_OPTIONS=${BUILD_NODE_OPTIONS} \
    UV_THREADPOOL_SIZE=2 \
    NEXT_TELEMETRY_DISABLED=1 \
    NODE_ENV=production

RUN npm run build


FROM node:22-slim AS runner

WORKDIR /app

ARG BACKEND_INTERNAL_URL=http://backend:8000
ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    NODE_OPTIONS=--max-old-space-size=384 \
    HOSTNAME=0.0.0.0 \
    PORT=3000 \
    HOME=/tmp \
    BACKEND_INTERNAL_URL=${BACKEND_INTERNAL_URL}

RUN groupadd --system --gid 10001 prepai \
    && useradd --system --uid 10001 --gid 10001 --home-dir /tmp --shell /sbin/nologin prepai

COPY --from=prod-deps --chown=root:root /app/node_modules ./node_modules
# Next.js runtime loads next.config.ts via transpileConfig; keep typescript offline
# so a read-only container never tries to run npm install at startup.
COPY --from=builder --chown=root:root /app/node_modules/typescript ./node_modules/typescript
COPY --from=builder --chown=root:root /app/package.json ./package.json
COPY --from=builder --chown=root:root /app/next.config.ts ./next.config.ts
COPY --from=builder --chown=root:root /app/tsconfig.json ./tsconfig.json
COPY --from=builder --chown=root:root /app/.next ./.next

RUN mkdir -p /app/.next/cache && chown -R 10001:10001 /app/.next/cache

USER 10001:10001

EXPOSE 3000

HEALTHCHECK --interval=15s --timeout=5s --start-period=25s --retries=5 \
    CMD ["node", "-e", "fetch('http://127.0.0.1:3000/').then(r=>process.exit(r.status<500?0:1)).catch(()=>process.exit(1))"]

CMD ["node", "node_modules/next/dist/bin/next", "start", "-H", "0.0.0.0", "-p", "3000"]
