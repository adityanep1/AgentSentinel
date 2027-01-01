FROM node:22-alpine AS build
WORKDIR /app
COPY package*.json .npmrc ./
COPY src src
COPY index.html vite.config.js ./
RUN --mount=type=tmpfs,target=/app/node_modules --mount=type=tmpfs,target=/root/.npm npm ci --no-audit --no-fund && npm run build

FROM alpine:3.25
RUN apk upgrade --no-cache && apk add --no-cache nginx
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/nginx.conf
USER nginx
ENTRYPOINT ["nginx","-g","daemon off;"]
