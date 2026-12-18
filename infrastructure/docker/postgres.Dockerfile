FROM postgres:17-alpine AS postgres-files
RUN apk upgrade --no-cache && rm -f /usr/local/bin/gosu

# Copy the cleaned filesystem so the final image has no layer containing gosu.
FROM scratch
COPY --from=postgres-files / /
ENV LANG=en_US.utf8 \
    PG_MAJOR=17 \
    PGDATA=/var/lib/postgresql/data
VOLUME ["/var/lib/postgresql/data"]
USER postgres
EXPOSE 5432
STOPSIGNAL SIGINT
ENTRYPOINT ["docker-entrypoint.sh"]
CMD ["postgres"]
