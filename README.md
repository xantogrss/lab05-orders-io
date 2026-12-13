# Restaurant Orders Import & Export System (Lab 05 — Variant 11)

Надійний модуль імпорту, валідації, логування та атомарного експорту даних про замовлення ресторану на Python (`>= 3.11`)[cite: 7, 9].

## Варіант та предметна область
**Варіант 11: Імпорт та експорт замовлень ресторану**[cite: 9].

Поля запису:
- `order_id` — додатне ціле число (`int > 0`)[cite: 9]
- `dish` — непуста назва страви (`str`)[cite: 9]
- `category` — категорія страви з дозволеного списку в `config.yaml` (`starters`, `mains`, `desserts`, `drinks`)[cite: 9]
- `price` — ціна (`float > 0`) у допустимому діапазоні `[min_price, max_price]` із `config.yaml`[cite: 9]
- `quantity` — кількість порцій (`int > 0`)[cite: 9]

Додатково під час серіалізації у JSON обчислюється `total_price` (`price * quantity`), а також формується підсумковий звіт експорту[cite: 7].

## Архітектура та ключові рішення
- **`pathlib.Path`** — кросплатформна робота зі шляхами та явне кодування `utf-8`[cite: 7].
- **Ієрархія винятків (`exceptions.py`)** — `ApplicationError` -> `ConfigurationError` / `DataError` (`DataImportError`, `RecordValidationError`, `DataExportError`) з полями `line_number` та `field` і ланцюжком винятків (`raise ... from error`)[cite: 7, 16].
- **Fail-fast конфігурація (`config.py` + `config.yaml`)** — завантаження через `yaml.safe_load()` і рання перевірка структури, типів, меж цін та наявності вхідного файлу[cite: 7, 9].
- **Streaming I/O та `RecordImporter` (`readers.py`)** — потокове читання CSV по рядках (`csv.DictReader` через генератор) без завантаження всього файлу в RAM, а також протокол `RecordImporter` з реалізаціями для `.csv`, `.json`/`.jsonl` та `.yaml`/`.yml`[cite: 7, 11].
- **Strict / Tolerant режими та статистика (`services.py`)** — `skip_invalid: false` зупиняє імпорт на першій помилці валідації; `skip_invalid: true` логує `WARNING`, збільшує лічильник `invalid` і продовжує обробку[cite: 7].
- **Context manager (`context.py`)** — власний генераторний context manager `logged_operation` для логування старту, часу виконання (`perf_counter`) та помилок[cite: 7].
- **Атомарний експорт (`exporters.py`)** — запис у тимчасовий `.tmp` файл з `flush()` та `os.fsync()`, заміна цільового файлу через `Path.replace()` або видалення `.tmp` і збереження попереднього файлу у разі помилки[cite: 7, 17].

## Структура проєкту

```text
restaurant_orders_io/
├── pyproject.toml
├── config.yaml
├── README.md
├── experiments.py
├── data/
│   └── orders.csv
├── output/
├── logs/
└── src/
    └── restaurant_orders_io/
        ├── __init__.py
        ├── main.py
        ├── config.py
        ├── exceptions.py
        ├── models.py
        ├── readers.py
        ├── validators.py
        ├── exporters.py
        ├── logging_config.py
        ├── context.py
        └── services.py