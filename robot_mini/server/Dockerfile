FROM python:3.12-slim
WORKDIR /app
COPY run.py brain_rules.json ./
COPY robot_server ./robot_server
# devices.json, brain.db, firmware.bin, firmware_version.txt gắn qua volume
EXPOSE 8766
CMD ["python", "run.py"]
