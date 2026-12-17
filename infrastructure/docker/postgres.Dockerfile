FROM postgres:17-trixie
RUN apt-get update && apt-get upgrade -y && rm -rf /var/lib/apt/lists/* \
    && rm /usr/local/bin/gosu
USER postgres
