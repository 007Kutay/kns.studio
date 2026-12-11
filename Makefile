.PHONY: up test trace reset

up:            ## Ofisi tarayıcıda aç (http://localhost:8765)
	uv run kns --arayuz

test:          ## Mock'lu testler (API anahtarı gerekmez)
	uv run pytest -q

trace:         ## Son görevlerin trace ve maliyeti
	uv run kns --trace

reset:         ## Hafızayı sıfırla (sentetik takvim baştan yüklenir)
	rm -f memory/office.db
