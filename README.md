# HalalSpot — каталог халяль-заведений Алматы

Веб-приложение на Django: кафе, мечети, намазханы и магазины с сертификатом ДУМК.

## Запуск сайта
```
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

## Тесты
Все тесты лежат в `core/tests.py` и запускаются одной командой:
```
python manage.py test
```
Подробный вывод (видно название каждого теста):
```
python manage.py test -v 2
```

Что проверяется:
- **Страницы:** главная, поиск, пагинация, страница заведения
- **Создание:** добавление места, отзыв, импорт из Word
- **Негативные сценарии:** гость без входа, пустое название, 404, неверный файл, запрос без CSRF

## Покрытие кода
```
pip install coverage
coverage run --source=core manage.py test
coverage report
```

## Автор
Аскар Карасай
