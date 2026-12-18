.PHONY: help db schema generate load validate test console excel powerbi cases docs all clean

VENV := ./.venv/bin
DB   := commerceiq

help:
	@grep -E '^[a-z-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*?## "};{printf "  \033[36m%-12s\033[0m %s\n",$$1,$$2}'

db: ## create the database
	createdb $(DB) || true

schema: db ## build the star schema
	psql -d $(DB) -f database/schemas/01_schemas.sql
	psql -d $(DB) -f database/schemas/02_dimensions.sql
	psql -d $(DB) -f database/schemas/03_facts.sql

generate: ## generate synthetic data from the seed
	$(VENV)/python src/generator/generate.py
	$(VENV)/python src/generator/generate_facts.py
	$(VENV)/python src/generator/generate_orders.py
	$(VENV)/python src/generator/generate_events.py

load: ## idempotent load into mart
	$(VENV)/python src/ingestion/load.py

validate: ## run the data quality assertions
	psql -d $(DB) -f sql/validation/01_data_quality_tests.sql

test: ## run the pytest suite
	$(VENV)/python -m pytest tests -q

console: ## run the Streamlit app
	$(VENV)/streamlit run dashboard/app.py

excel: ## build the management workbook
	$(VENV)/python src/reporting/build_excel.py

powerbi: ## export Power BI source extracts
	$(VENV)/python src/reporting/export_powerbi.py

cases: ## regenerate the case studies with live figures
	$(VENV)/python src/reporting/build_case_studies.py

docs: ## regenerate the static console data and the data dictionary
	$(VENV)/python src/reporting/export_json.py
	$(VENV)/python src/reporting/build_data_dictionary.py

all: schema generate load validate test docs excel powerbi cases ## full rebuild

clean: ## drop generated data (keeps the database)
	rm -f data/generated/*.csv data/generated/*.pkl data/generated/*.npy
