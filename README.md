# HandPilot

Control your desktop cursor with your hand. HandPilot uses the webcam, detects
your hand with MediaPipe and turns its movements into mouse actions.

## Stack

- Python 3.11
- OpenCV: webcam capture and preview window
- MediaPipe Hands: hand landmark detection
- pynput: mouse control (X11)
- Docker / Docker Compose: development environment

## Requirements

- Linux with an **X11** session (Wayland blocks synthetic mouse input)
- A webcam (`/dev/video0` by default)
- Docker **Engine** (native). Docker Desktop runs containers inside a VM, so it
  cannot reach the webcam or the X11 display.

## Running

```bash
make build    # build the image
make run      # start HandPilot (m: mouse on/off, s: smoothing on/off, +/-: smoothing, q or Esc: quit)
make check    # check camera, display and libraries, then exit
make shell    # open a shell in the container
```

Without make:

```bash
xhost +local:docker
DOCKER_CONTEXT=default docker compose up --build
```

`DOCKER_CONTEXT=default` makes sure the native engine is used even if Docker
Desktop is installed (Docker Desktop makes itself the default when it starts).
The Makefile already sets it.

To use another camera, set `HANDPILOT_CAMERA` (for example
`HANDPILOT_CAMERA=1`) in `.env`. If it is not `/dev/video0`, also update the
device in `docker-compose.yml`.

## Gestures

Press `m` in the HandPilot window to turn mouse control on.

| Gesture | Action |
|---|---|
| Point with the index finger | Move the cursor |
| Quick pinch (thumb + index) | Left click |
| Hold the pinch (thumb + index) | Drag, until you open the fingers |
| Pinch thumb + middle | Right click |
| Index + middle up, ring + pinky folded, move the hand up/down | Scroll (further = faster) |

## Project layout

```
src/handpilot/     application code
Dockerfile         container image
docker-compose.yml webcam + X11 wiring
```

## Roadmap

- [x] Project structure and Docker setup
- [x] Webcam capture
- [x] Hand landmark detection
- [x] Index finger moves the cursor
- [x] Pinch to click (thumb + index: left, thumb + middle: right)
- [x] Cursor smoothing (One Euro Filter)
- [x] Scroll and drag gestures
