.PHONY: help dev test cov train eval eval-seoul demo seed clean package

PY ?= python3

help:
	@echo "make dev         - start Repath on http://127.0.0.1:8000"
	@echo "make test        - run the full unittest suite (182 tests)"
	@echo "make cov         - tests with a coverage report on app/ (needs coverage.py)"
	@echo "make train       - retrain the classifier and print a holdout report"
	@echo "make eval        - honest evaluation (holdout + vague-input abstention)"
	@echo "make eval-seoul  - three 25-item Seoul sets (fixed, unseen, paraphrased), EN + KO"
	@echo "make demo        - print a scripted API tour of the golden path"
	@echo "make clean       - remove the local demo database and retrain the model"
	@echo "make package     - build the submission tarball (see scripts/package.sh)"

dev:
	$(PY) -m app

test:
	$(PY) -m unittest discover -s tests -t . -v

cov:
	$(PY) -m coverage run --source=app -m unittest discover -s tests -t .
	$(PY) -m coverage report --fail-under=70

train:
	$(PY) -m app.train

eval:
	$(PY) scripts/evaluate.py

eval-seoul:
	$(PY) scripts/evaluate_seoul.py

demo:
	$(PY) scripts/demo_tour.py

seed:
	$(PY) scripts/seed_demo.py

clean:
	rm -rf var data/model.json .coverage
	$(PY) -m app.train

package:
	sh scripts/package.sh
