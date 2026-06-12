FROM python:3.11-slim

WORKDIR /sandbox
COPY . /sandbox

# Run containers with hardening from host side:
# --network=none --read-only --cap-drop=ALL --pids-limit=128 --memory=512m
CMD ["python", "-c", "print('sandbox ready')"]
