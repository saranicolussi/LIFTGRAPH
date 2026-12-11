.PHONY: data build verify demo
data:
	python3 data/generator/generate_data.py data/csv && python3 data/generator/checks.py
build:
	python3 -m liftgraph.build
verify:
	python3 -m liftgraph.verify
demo:
	python3 -m liftgraph.ask demo
