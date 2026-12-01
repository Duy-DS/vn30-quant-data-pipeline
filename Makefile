COMPOSE := docker compose -f docker/docker-compose.yml

.PHONY: up-web up-pipeline up-all down logs-web ps test

up-web:
	$(COMPOSE) --profile web up -d --build

up-pipeline:
	$(COMPOSE) --profile pipeline up -d --build

up-all:
	$(COMPOSE) --profile pipeline --profile web up -d --build

down:
	$(COMPOSE) --profile "*" down --remove-orphans

logs-web:
	$(COMPOSE) --profile web logs -f

ps:
	$(COMPOSE) --profile "*" ps

test:
	pytest -q
	npm --prefix frontend run typecheck && npm --prefix frontend run test
