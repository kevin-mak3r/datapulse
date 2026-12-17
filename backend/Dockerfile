FROM python:3.12-slim-trixie
WORKDIR /app
RUN apt-get update && apt-get upgrade -y && rm -rf /var/lib/apt/lists/*
COPY requirements.lock .
RUN pip install --no-cache-dir -r requirements.lock && useradd -m pulse
COPY . .
USER pulse
EXPOSE 8000
CMD ["uvicorn","main:app","--host","0.0.0.0","--no-access-log"]
