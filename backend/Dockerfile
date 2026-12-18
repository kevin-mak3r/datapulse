FROM python:3.12-alpine3.25
WORKDIR /app
RUN apk upgrade --no-cache && adduser -D pulse
COPY requirements.lock .
RUN pip install --no-cache-dir -r requirements.lock
COPY . .
USER pulse
EXPOSE 8000
CMD ["uvicorn","main:app","--host","0.0.0.0","--no-access-log"]
