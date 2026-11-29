PYTHON ?= python3
MAVEN ?= mvn
UV ?= uv

.PHONY: docs serve test test-rust test-go test-python test-java test-ts

docs:
	python tools/sync_docs.py
	mkdocs build

serve:
	python tools/sync_docs.py
	mkdocs serve

test: test-rust test-go test-python test-java test-ts

test-rust:
	cargo test --manifest-path rust/Cargo.toml

test-go:
	cd go && go test ./...

test-python:
	cd python/api && $(UV) run --with-requirements requirements.txt python -m unittest discover -s tests -v

test-java:
	$(MAVEN) -B -ntp -f java/pom.xml test

test-ts:
	cd typescript && node --test test/*.test.mjs
