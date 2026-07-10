# Шакиров Данила Алексеевич
# Что изменил:
### Реализована загрузка файлов чанками по 1 МБ вместо чтения всего файла в ram.
### Реализована отдача файлов через StreamingResponse (потоковое чтение).
### Optional вместо ... | None, добавил relationship если в будущем нужно будет узнать алерт конкретного файла
### добавил database.py 
### title не может быть пустым в schemas.py


Запуск:

```docker compose -f docker-compose.dev.yml up```
```docker exec -it backend alembic upgrade head```
Открыть фронт: http://localhost:3000/test
Открыть бэк: http://localhost:8000/docs