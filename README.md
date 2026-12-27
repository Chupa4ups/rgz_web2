# РГЗ. WEB-программирование

**Вариант 26. База (бытовая техника).**

## Запуск

Создать виртуальное окружение, установить Flask и psycopg2:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install flask psycopg2-binary
```

Создать пользователя и БД через pgAdmin (две отдельные команды в Query Tool базы postgres):

```sql
CREATE USER warehouse_user WITH PASSWORD 'warehouse_password';
CREATE DATABASE warehouse OWNER warehouse_user;
```

Подключиться к warehouse от имени warehouse_user и выполнить содержимое файла database.sql.
В rgz.py в функции db_connect() указаны параметры подключения. Если у вас они другие, задайте переменные DB_HOST, DB_NAME, DB_USER, DB_PASSWORD или измените параметры локально, не сохраняя реальные пароли в GitLab.

```powershell
python app.py
```

Адрес: http://127.0.0.1:5000/rgz/

Демонстрационная учётная запись: kladovshik, пароль Sklad2026!.
Для размещения на хостинге замените демонстрационный пароль хэшем своего пароля (generate_password_hash) в БД и задайте постоянный SECRET_KEY через переменную окружения. Саморегистрации на сайте нет.
