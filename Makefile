.PHONY: test install web-build sam-build

install:
	python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements-dev.txt

test:
	pytest -q

web-build:
	cd web && npm ci && npm run build

sam-build:
	sam build -t infra/template.yaml

sam-deploy:
	sam deploy -t infra/template.yaml --guided
