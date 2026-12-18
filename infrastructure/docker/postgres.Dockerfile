FROM postgres:17-alpine
RUN apk upgrade --no-cache && rm /usr/local/bin/gosu
USER postgres
