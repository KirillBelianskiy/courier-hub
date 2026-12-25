.DEFAULT_GOAL := help
export UV_CACHE_DIR ?= $(CURDIR)/.uv-cache
export PYTHONUTF8 ?= 1
COMPOSE = docker compose
UV = uv run --no-sync
LOAD_PORT ?= 55433
TEST_PORT ?= 55434
LOAD_PROJECT ?= courier-hub-load
TEST_PROJECT ?= courier-hub-tests
LOAD = $(COMPOSE) -p $(LOAD_PROJECT)
TEST = $(COMPOSE) -p $(TEST_PROJECT)

.PHONY: help init up down logs migrate seed seed-load test test-db lint format benchmark demo down-extra verify

help: ## Список команд
	@awk 'BEGIN {FS = ":.*## "} /^[a-z-]+:.*## / {printf "  %-14s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

init: ## Создать .env с новыми секретами только для пустого демостенда
	$(UV) python -m scripts.init_demo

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

seed-load benchmark: private export DB_NAME = courier_hub_load
seed-load benchmark: private export DB_PORT = $(LOAD_PORT)
seed-load: ## Запустить отдельную БД и загрузить от 100 000 строк
	$(LOAD) up --wait postgres
	$(LOAD) run --rm --build migrate
	$(LOAD) run --rm migrate python -m scripts.seed load --rows 100000 --seed 42 --if-empty

test: ## Pytest с покрытием, для postgres экспортируйте COURIER_TEST_ADMIN_DSN
	$(UV) pytest --cov=app --cov=scripts --cov-report=term-missing $(ARGS)

test-db: private export DB_NAME = courier_test
test-db: private export DB_PORT = $(TEST_PORT)
test-db: private export TEST_DB_PORT = $(TEST_PORT)
test-db: ## Поднять отдельную PostgreSQL 17 и запустить полный pytest
	$(TEST) up --wait postgres
	$(UV) python -m scripts.test_postgres $(ARGS)

lint: ## Ruff, форматирование и строгий mypy
	$(UV) ruff check .
	$(UV) ruff format --check .
	$(UV) mypy app scripts migrations tests main.py

format: ## Применить автоисправления Ruff и форматирование
	$(UV) ruff check --fix .
	$(UV) ruff format .

demo: ## Проверить три сценария и отчёты через локальный HTTP
	$(UV) python -m scripts.demo

benchmark: private export DB_HOST = 127.0.0.1
benchmark: seed-load ## Подготовить стенд, снять планы на нагрузочной базе и заполнить таблицу
	$(UV) python -m scripts.benchmark --update-docs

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
