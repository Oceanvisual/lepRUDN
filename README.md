# Прогноз подтоплений ЛЭП

Демонстрационный Streamlit-проект для прогноза рисков подмыва опор ЛЭП в районе Назрани и р. Сунжа.

## Требования

- **Python 3.10+** (удобно 3.11–3.13). На очень новых версиях Python возможны ограничения колёс у `pandas` — тогда обновите `pip` или используйте 3.12.
- Доступ в интернет для Overpass API (при сбое включится локальный fallback координат).

## Установка и запуск

Из корня репозитория (после `git clone`):

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt
streamlit run main.py
```

Либо через Makefile (macOS / Linux):

```bash
make install
make run
```

Браузер: **http://localhost:8501** (или порт из вывода Streamlit, если 8501 занят).

## Карта (Mapbox / без токена)

Приложение работает в двух режимах:

- если есть `MAPBOX_API_KEY` — используется стиль Mapbox;
- если токена нет — автоматически включается бесплатная подложка CARTO (без токена).

Для включения Mapbox (опционально):

1. Зарегистрируйте токен на [mapbox.com](https://www.mapbox.com/).
2. Либо экспорт перед запуском: `export MAPBOX_API_KEY=pk.…`
3. Либо файл **`.streamlit/secrets.toml`** (каталог не коммитится в git):

   ```toml
   MAPBOX_API_KEY = "pk.…"
   ```

Без токена карта тоже отображается (через CARTO fallback).

## Что внутри

- `main.py` — точка входа и компоновка дашборда
- `modules/data_gen.py` — Overpass API, fallback координат, расчёт рисков
- `modules/ui_components.py` — загрузочная анимация, карточки, PyDeck-карта
- `assets/style.css`, `assets/logo_sunzha_lep.svg` — UI и логотип

## Особенности

- Реальные OSM-данные опор (`power=tower`) через Overpass API
- Безопасный fallback на локальные координаты при сбоях API
- Детерминированный риск-движок (green / yellow / red)
- Явный индикатор источника данных (`LIVE/FALLBACK`)
- Экспорт CSV по критическим опорам

## Источники Overpass

По умолчанию приложение перебирает несколько endpoint'ов Overpass (включая зеркала и Mail.ru Overpass Turbo API) и берет первый доступный.

Можно принудительно задать endpoint:

```bash
export OVERPASS_URL="https://maps.mail.ru/osm/tools/overpass/api/interpreter"
```

## Перед пушем в git

- Убедитесь, что **не** коммитите `.venv/`, `.streamlit/secrets.toml` и токены (уже в `.gitignore`).
- На чистой машине: `pip install -r requirements.txt` из корня проекта и `streamlit run main.py` из того же каталога (относительные пути к `assets/`).
