.DEFAULT_GOAL := help
export UV_CACHE_DIR ?= $(CURDIR)/.uv-cache
COMPOSE = docker compose
UV = uv run --no-sync
LOAD_PORT ?= 55433
TEST_PORT ?= 55434
LOAD = DB_NAME=courier_hub_load DB_PORT=$(LOAD_PORT) $(COMPOSE) -p courier-hub-load
TEST = DB_NAME=courier_test DB_PORT=$(TEST_PORT) $(COMPOSE) -p courier-hub-tests

.PHONY: help init up down logs migrate seed seed-load test test-db lint format benchmark demo down-extra verify

help: ## Список команд
	@awk 'BEGIN {FS = ":.*## "} /^[a-z-]+:.*## / {printf "  %-14s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

init: ## Создать .env с новыми секретами только для пустого демостенда
	@umask 077 && python3 -m scripts.init_demo

up: ## Собрать приложение и дождаться healthcheck
	$(COMPOSE) up --build --wait --wait-timeout 180 app

down: ## Остановить демостенд, сохранить том
	$(COMPOSE) down

logs: ## Следить за логами
	$(COMPOSE) logs --tail 100 -f

migrate: ## Обновить схему основной базы
	$(COMPOSE) run --rm --build migrate

seed: ## Наполнить пустую базу *_demo
	$(COMPOSE) run --rm migrate python -m scripts.seed standard --seed 42

seed-load: ## Запустить отдельную БД и загрузить от 100 000 строк
	$(LOAD) up --wait postgres
	$(LOAD) run --rm --build migrate
	$(LOAD) run --rm migrate python -m scripts.seed load --rows 100000 --seed 42 --if-empty

test: ## Pytest с покрытием, для postgres экспортируйте COURIER_TEST_ADMIN_DSN
	$(UV) pytest --cov=app --cov=scripts --cov-report=term-missing $(ARGS)

test-db: ## Поднять отдельную PostgreSQL 17 и запустить полный pytest
	$(TEST) up --wait postgres
	TEST_DB_PORT=$(TEST_PORT) $(UV) python -m scripts.test_postgres $(ARGS)

lint: ## Ruff, форматирование и строгий mypy
	$(UV) ruff check .
	$(UV) ruff format --check .
	$(UV) mypy app scripts migrations tests main.py

format: ## Применить автоисправления Ruff и форматирование
	$(UV) ruff check --fix .
	$(UV) ruff format .

demo: ## Проверить три сценария и отчёты через локальный HTTP
	$(UV) python -m scripts.demo

benchmark: seed-load ## Подготовить стенд, снять планы на нагрузочной базе и заполнить таблицу
	DB_HOST=127.0.0.1 DB_NAME=courier_hub_load DB_PORT=$(LOAD_PORT) $(UV) python -m scripts.benchmark --update-doc

down-extra: ## Остановить тестовую и нагрузочную БД, сохранить тома
	$(TEST) down
	$(LOAD) down

verify: ## Полная проверка на новых пустых томах после init и uv sync
	$(MAKE) lint
	$(MAKE) up
	$(MAKE) seed
	$(MAKE) demo
	$(MAKE) test-db
	$(MAKE) benchmark
