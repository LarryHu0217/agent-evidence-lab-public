PYTHON ?= python3

.PHONY: demo report check

demo:
	$(PYTHON) -B replay.py demo/atlas.json

report:
	$(PYTHON) -B report.py
	$(PYTHON) -B build_demo.py

check:
	$(PYTHON) -B -m unittest -v
	$(PYTHON) -B report.py --check
	$(PYTHON) -B build_demo.py --check
