FROM python:3.12-slim
# ffmpeg: giai ma MP3 cua edge-tts sang WAV cho robot
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY run.py brain_rules.json CHANGELOG.md firmware_notes.txt ./
COPY robot_server ./robot_server
COPY vendor ./vendor
# devices.json, brain.db, sales.db, firmware.bin gan qua volume
EXPOSE 8766
CMD ["python", "run.py"]
