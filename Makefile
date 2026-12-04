.PHONY: install run test lint inspect-datasets verify-datasets

install:
	python -m pip install -r requirements.txt

run:
	uvicorn backend.app.main:app --reload

test:
	pytest

lint:
	ruff check backend ml scripts

inspect-datasets:
	python scripts/datasets/inspect_datasets.py

verify-datasets:
	python scripts/datasets/verify_datasets.py

validate-datasets:
	python scripts/datasets/validate_training_data.py
