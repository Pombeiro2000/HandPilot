.PHONY: build run shell down

export UID := $(shell id -u)
export GID := $(shell id -g)

build:
	docker compose build

run:
	xhost +local:docker > /dev/null
	docker compose up

shell:
	xhost +local:docker > /dev/null
	docker compose run --rm handpilot bash

down:
	docker compose down
