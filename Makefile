.PHONY: help install dev test lint format clean docker-up docker-down deploy

help:
	@echo "Recommendation Engine Development Commands"
	@echo "=========================================="
	@echo "make install      - Install dependencies"
	@echo "make dev          - Start development environment"
	@echo "make test         - Run all tests"
	@echo "make lint         - Run linting checks"
	@echo "make format       - Format code"
	@echo "make clean        - Clean up generated files"
	@echo "make docker-up    - Start Docker services"
	@echo "make docker-down  - Stop Docker services"
	@echo "make logs         - View service logs"
	@echo "make deploy       - Deploy to Kubernetes"

install:
	pip install -r requirements.txt
	cd frontend && npm install

dev:
	docker-compose up -d
	@echo "Services started on:"
	@echo "  API: http://localhost:8000"
	@echo "  Dashboard: http://localhost:3000"
	@echo "  Grafana: http://localhost:3000 (admin/admin)"
	@echo "  Prometheus: http://localhost:9090"

test:
	pytest backend/tests/ -v --cov=backend --cov-report=html

test-unit:
	pytest backend/tests/unit/ -v

test-integration:
	pytest backend/tests/integration/ -v

test-load:
	locust -f tests/load/locustfile.py --host=http://localhost:8000

lint:
	flake8 backend/ --max-line-length=120
	black --check backend/ frontend/src/

format:
	black backend/ frontend/src/
	isort backend/ frontend/src/

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	rm -rf .pytest_cache .coverage htmlcov
	rm -rf frontend/node_modules frontend/build

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

docker-build:
	docker-compose build

logs:
	docker-compose logs -f api

logs-all:
	docker-compose logs -f

db-init:
	docker-compose exec postgres psql -U admin -d recommendation_db -f /docker-entrypoint-initdb.d/init.sql

db-migrate:
	alembic upgrade head

healthcheck:
	@curl -s http://localhost:8000/health | python -m json.tool

deploy:
	kubectl apply -f k8s/api-deployment.yaml
	kubectl apply -f k8s/database.yaml
	kubectl apply -f k8s/cache.yaml
	kubectl rollout status deployment/api-deployment -n recommendation-engine

deploy-canary:
	kubectl set image deployment/api-deployment api=recommendation-engine/api:canary -n recommendation-engine
	kubectl rollout status deployment/api-deployment -n recommendation-engine --timeout=5m

deploy-rollback:
	kubectl rollout undo deployment/api-deployment -n recommendation-engine

build-image:
	docker build -f Dockerfile.api -t recommendation-engine/api:$(VERSION) .
	docker push recommendation-engine/api:$(VERSION)

stress-test:
	@python tests/stress_test.py

integration-test:
	docker-compose up -d
	sleep 10
	pytest backend/tests/integration/ -v
	docker-compose down

validate-models:
	python backend/tests/validate_models.py

benchmark:
	python tests/benchmark.py

profile:
	python -m cProfile -s cumulative -o profile.stats backend/app.py

generate-docs:
	cd docs && sphinx-build -b html . _build

watch-logs:
	tail -f logs/*.log

redis-cli:
	docker-compose exec redis redis-cli

psql:
	docker-compose exec postgres psql -U admin -d recommendation_db

kafka-topics:
	docker-compose exec kafka kafka-topics --list --bootstrap-server localhost:9092

prometheus-query:
	@echo "Open http://localhost:9090 in your browser"

grafana-dashboard:
	@echo "Open http://localhost:3000 in your browser"
	@echo "Login: admin/admin"

version:
	@grep '__version__' backend/app.py | head -1

# Development utilities
repl:
	python -i -c "import sys; sys.path.insert(0, 'backend')"

watch-tests:
	pytest-watch backend/tests/ -n

check-security:
	bandit -r backend/

check-types:
	mypy backend/

all-checks: lint check-types check-security test
