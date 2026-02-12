.PHONY: bootstrap up down logs run-pipeline run-pipeline-no-generate dbt-run dbt-test test verify clean

bootstrap:
	python3 -m pip install --user --upgrade pip
	python3 -m pip install --user -r requirements.txt

up:
	docker compose up -d postgres

down:
	docker compose down --remove-orphans

logs:
	docker compose logs -f --tail=150

run-pipeline:
	docker compose run --rm runner python scripts/run_pipeline.py

run-pipeline-no-generate:
	docker compose run --rm runner python scripts/run_pipeline.py --no-generate

dbt-run:
	docker compose run --rm runner dbt run --project-dir /app/dbt --profiles-dir /app/dbt/profiles

dbt-test:
	docker compose run --rm runner dbt test --project-dir /app/dbt --profiles-dir /app/dbt/profiles

test:
	docker compose run --rm runner pytest -q

verify:
	bash scripts/smoke_verify.sh

clean:
	rm -rf data/generated/*
