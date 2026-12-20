FROM python:3.11-slim

# System libraries for OpenCV's GUI (Qt/X11), the webcam (V4L2) and pynput (Xlib/XTest).
# gcc + headers are needed to build evdev, a pynput dependency on Linux.
RUN apt-get update && apt-get install -y --no-install-recommends \
        libgl1 \
        libgles2 \
        libegl1 \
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

# MediaPipe hand landmark model (kept outside src/ so the dev volume doesn't hide it)
ADD --chown=app:app \
    https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/latest/hand_landmarker.task \
    /app/models/hand_landmarker.task
ENV HANDPILOT_MODEL=/app/models/hand_landmarker.task

COPY --chown=app:app src/ src/

CMD ["python", "-m", "handpilot"]
