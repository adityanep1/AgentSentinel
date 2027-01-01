FROM postgres:16-alpine AS database
RUN apk upgrade --no-cache && apk add --no-cache su-exec && sed -i 's/exec gosu postgres/exec su-exec postgres/g' /usr/local/bin/docker-entrypoint.sh && unlink /usr/local/bin/gosu

FROM redis:7-alpine AS broker
RUN apk upgrade --no-cache
USER redis
