.PHONY: build run check shell down

# Always use the native Docker Engine: Docker Desktop runs in a VM and can't reach
# the webcam or the X11 display (and it switches the default context when it starts).
export DOCKER_CONTEXT := default

export UID := $(shell id -u)
export GID := $(shell id -g)

build:
	docker compose build

run:
	xhost +local:docker > /dev/null
	docker compose up

check:
	xhost +local:docker > /dev/null
	docker compose run --rm handpilot python -m handpilot --check

shell:
	xhost +local:docker > /dev/null
	docker compose run --rm handpilot bash

down:
	docker compose down
