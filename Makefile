.PHONY: up test trace reset

up:            ## Ofisi aç (etkileşimli)
	uv run kns

test:          ## Mock'lu testler (API anahtarı gerekmez)
	uv run pytest -q

trace:         ## Son görevlerin trace ve maliyeti
	uv run kns --trace

reset:         ## Hafızayı sıfırla (sentetik takvim baştan yüklenir)
	rm -f memory/office.db
