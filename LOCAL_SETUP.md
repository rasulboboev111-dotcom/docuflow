# Инструкция по запуску DocuFlow на локальном сервере

Проект использует Django, Docker, PostgreSQL, MinIO и OnlyOffice. Ниже приведены два способа запуска.

---

## Способ 1: Через Docker (Рекомендуемый)

### На Windows:
1. **Установите Docker Desktop** и запустите его.
2. **Откройте терминал** в корне проекта.
3. **Запустите**: `docker-compose up --build`

### На Ubuntu Server:
1. **Установите Docker и Compose** (если нет):
   ```bash
   sudo apt update
   sudo apt install docker.io docker-compose -y
   sudo systemctl start docker
   sudo usermod -aG docker $USER
   ```
   *(После добавления в группу перезайдите в систему)*
2. **Запустите проект**:
   ```bash
   sudo docker-compose up --build -d
   ```
   *Флаг `-d` запустит сервер в фоновом режиме.*

4. **Дождитесь завершения**: Система сама создаст базу данных, применит миграции и создаст начальных пользователей.
5. **Откройте в браузере**: `http://localhost:8000` (или IP сервера Ubuntu)

---

## Способ 2: Ручной запуск (через venv)
Если вы хотите запускать Django напрямую через Python.

### 1. Подготовка окружения
1. **Активируйте venv**:
   ```powershell
   .\venv\Scripts\activate
   ```
2. **Установите зависимости**:
   ```bash
   pip install -r requirements.txt
   ```

### 2. Запуск инфраструктуры (Важно!)
Для работы системы нужны база данных, MinIO и OnlyOffice. Проще всего запустить только их через Docker, а Django — локально:
```bash
# Запустить всё кроме веб-сервера Django
docker-compose up db minio onlyoffice
```

### 3. Настройка .env
Убедитесь, что в файле `.env` указаны правильные доступы. Для локального запуска (не внутри Docker) измените хосты на `localhost`:
```env
DATABASE_URL=postgres://postgres:rasul2007@localhost:5432/docuflow_db
MINIO_STORAGE_ENDPOINT=localhost:9000
ONLYOFFICE_SERVER_URL=http://localhost:8080
```

### 4. Запуск Django
1. **Примените миграции**:
   ```bash
   python manage.py migrate
   ```
2. **Создайте пользователей (если первый запуск)**:
   ```bash
   python manage.py seed_users
   ```
3. **Запустите сервер**:
   ```bash
   python manage.py runserver
   ```

---

## Доступ в админку и сервисы
- **Django**: [http://localhost:8000](http://localhost:8000)
- **MinIO Console (Хранилище)**: [http://localhost:9001](http://localhost:9001) (логин/пароль: `minioadmin` / `minioadmin`)
- **OnlyOffice**: [http://localhost:8080](http://localhost:8080)

> [!TIP]
> При локальном запуске (через `python manage.py runserver`) убедитесь, что Docker запущен и контейнеры `db`, `minio` и `onlyoffice` находятся в статусе **Running**.
