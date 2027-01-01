FROM grafana/grafana:13.4.1
USER root
# Only the bundled Prometheus datasource is used. This is a build layer, never a volume.
RUN apk upgrade --no-cache && cd /usr/share/grafana/data/plugins-bundled && test -d prometheus && find . -mindepth 1 ! -path './prometheus*' -delete
USER 472
