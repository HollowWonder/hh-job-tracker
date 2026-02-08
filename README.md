# HH.ru Vacancy Parser and Analyzer

Парсер вакансий с HH.ru через бесплатный API HH.ru. Парсер собирает актуальные вакансии по заданным параметрам, конвертирует зарплату в основную валюту, сохраняет в базу и строит шаблонные графики.

## Возможности

- Получение вакансий через официальный API HH.ru (без скрапинга HTML)
- Конвертация зарплат в основную валюту (по умолчанию USD)
- Сохранение данных в нормализованную SQLite-базу
- Фильтрация по опыту, зарплате, графику, региону и другим параметрам
- Построение графиков по шаблонам (гистограммы, барчарты, пироги)
- CLI-интерфейс для запуска парсинга, фильтрации и графиков

## Установка

```bash
git clone https://github.com/HollowWonder/hh-job-tracker.git
cd hh-parse

python -m venv venv
source venv/bin/activate # Linux/Mac
.venv\Scripts\activate # Windows

pip install -r requirements.txt
```

## Быстрый старт

```bash
python3 main.py --help

python3 main.py parse 

python3 main.py filter

python main.py chart salary_distribution
python main.py chart schedule_bar
```

 - `parse` - Запускает полный парсинг
 - `filter` - Применяет фильтры и сохраняет их в папку data/tmp/
 - `chart` - Строит графики по шаблонам. Ознакомится с имеющимися шаблонами можно в словаре CHART_TEMPLATES находящимся в файле core/charts.py 

## Скриншоты

 - [Пример графиков](screenshot/g1.png "График распределения зарплат")
 - [Пример графиков](screenshot/g2.png "График распределения по графику работы")
 - [Пример sql базы данных](screenshot/sql.png "первые 10 вакансий")
 - [Пример csv таблицы](screenshot/csv.png "отфильтрованная таблица")

## Структура проекта

 - `core/`
    - `APIparse.py` - Парсер
    - `charts.py` - Построение графиков
    - `filter.py` - Фильтры
 - `db/`
    - `sql_handler.py` - Управление основной базой данных
 - `interface/`
    - `CLI.py` - Консольный интерфейс
 - `tests/`
    - `multitest` - Тесты
    - `testdata` - База данных для тестов
 - `data/`
    - `logs/` - Логи
    - `tmp/` - Хранилище для переменных баз данных
    - `charts/` - Графики
    - `database.db` - Основаня база данных sql
    - `vacancies.json` - Временная база данных json
 - `config.py` - Конфигурации
 - `main.py` - Запуск программы 
 - `README.md`
 - `.gitignore`
 - `LICENSE` - MIT
 - `requirements.txt` - Зависимости/список пакетов

## Настройка

Основные параметры можно менять в `config.py`:    
```python
SETTINGS: dict[str, str] = {
    "MAIN_CURRENCY": "USD",
    "FILTER": {
        "salary_from": [100, None],
        "salary_to": [1000,2000],
        "experience": "Нет опыта",
    },
    "API_PARAMS": {
        'area': 113,
        'per_page': 100,
        'industry': 7,
        'page': 0
    }
}
```

 - `MAIN_CURRENCY`: обозначение валюты
 - `FILTER`: фильтры можно добавлять/удалять/изменять. Узнать что можно отфильтровывать можно на основе sql базы данных или cvs таблиц
 - `API_PARAMS`: все параметры можно найти в официальной документации API HH.ru: https://api.hh.ru/openapi/redoc#tag/Poisk-vakansij/Klastery-v-poiske-vakansij

 ## Тесты

```bash
pytest tests/multitest.py
```

## Лицензия

MIT License — используй, модифицируй, распространяй свободно.