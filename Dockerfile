FROM python:3.11-slim
LABEL org.opencontainers.image.title="AgroSky AI" org.opencontainers.image.description="Crop monitoring with drones and AI"
RUN apt-get update && apt-get install -y --no-install-recommends libglib2.0-0 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV CROP_MONITOR_HOME=/data CROP_LAN=1
VOLUME /data
ENV PORT=8501 PYTHONUNBUFFERED=1
EXPOSE 8501
# server.py: Streamlit + keep-alive + Telegram bot (token bo'lsa)
CMD ["python", "server.py"]
