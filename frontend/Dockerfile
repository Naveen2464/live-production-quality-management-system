# ==========================================
# Nidec Live Production & Quality Management System
# Frontend Multi-Stage Dockerfile (Node 20 + Nginx Alpine)
# ==========================================

# Stage 1: Build Static Bundle
FROM node:20-alpine AS builder

WORKDIR /app

# Install dependencies cleanly
COPY package*.json ./
RUN npm ci

# Copy frontend source and build optimized distribution
COPY . .
RUN npm run build

# Stage 2: Serve via Nginx
FROM nginx:1.25-alpine AS runner

# Remove default nginx static assets
RUN rm -rf /usr/share/nginx/html/*

# Copy build artifacts
COPY --from=builder /app/dist /usr/share/nginx/html

# Copy custom reverse-proxy and caching configuration
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Security: Non-root user permissions for nginx caches and pid
RUN touch /var/run/nginx.pid && \
    chown -R nginx:nginx /var/run/nginx.pid /usr/share/nginx/html /var/cache/nginx /var/log/nginx

USER nginx

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD wget -qO- http://localhost:80/healthz || exit 1

CMD ["nginx", "-g", "daemon off;"]
