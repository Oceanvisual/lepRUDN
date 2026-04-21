PYTHON=.venv/bin/python
PIP=.venv/bin/pip
STREAMLIT=.venv/bin/streamlit

.PHONY: venv install run clean

venv:
	python3 -m venv .venv
	$(PIP) install --upgrade pip

install: venv
	$(PIP) install -r requirements.txt

run:
	$(STREAMLIT) run main.py --server.port 8501

clean:
	rm -rf .venv __pycache__ .streamlit
