FROM python:3.11-slim

# System libraries for OpenCV's GUI (Qt/X11), the webcam (V4L2) and pynput (Xlib/XTest).
# gcc + headers are needed to build evdev, a pynput dependency on Linux.
RUN apt-get update && apt-get install -y --no-install-recommends \
        libgl1 \
        libglib2.0-0 \
        libsm6 \
        libxext6 \
        libxrender1 \
        libxtst6 \
        libx11-6 \
        libxcb1 \
        libxkbcommon-x11-0 \
        libfontconfig1 \
        libv4l-0 \
        gcc \
        libc6-dev \
        linux-libc-dev \
    && rm -rf /var/lib/apt/lists/*

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Non-root user with the same UID as the host user so X11 and the webcam work
ARG UID=1000
ARG GID=1000
RUN groupadd -g ${GID} app && useradd -m -u ${UID} -g ${GID} -G video app
USER app

COPY --chown=app:app src/ src/

CMD ["python", "-m", "handpilot"]
