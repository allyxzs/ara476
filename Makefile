.PHONY: test demo serve grafico check assets

test:
	PYTHONPATH=src python3 -m unittest discover -s tests -v

demo:
	./bin/ara476 demo

serve:
	./bin/ara476 serve

grafico:
	./bin/ara476 grafico

assets:
	python3 tools/make_assets.py

check: test demo
	./bin/ara476 grafico /tmp/ara476-grafico.svg
	diff assets/grafico.svg /tmp/ara476-grafico.svg
