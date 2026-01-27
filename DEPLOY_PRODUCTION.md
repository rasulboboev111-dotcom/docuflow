# Инструкция по деплою DocuFlow в продакшн (Ubuntu)

Эта инструкция поможет вам настроить проект на реальном сервере с использованием домена и IP.

---

## 1. Настройка Домена (DNS)
Перед началом настройки сервера:
1. Зайдите в панель управления вашего домена (например, Reg.ru, GoDaddy и т.д.).
2. Создайте **A-запись**:
   - **Host**: `@` (или ваш поддомен, например `docs`)
   - **Value**: Публичный IP вашего сервера (например `95.163.x.x`)
3. Сохраните изменения. Обновление DNS может занять от 1 до 24 часов.

---

## 2. Настройка проекта на сервере
Склонируйте проект и перейдите в папку:
```bash
git clone <url_вашего_репозитория>
cd docuflow
```

Отредактируйте файл **`.env`**. Это самый важный шаг для работы домена:

```env
# Основные настройки
DEBUG=False
SECRET_KEY=сгенерируйте_сильный_ключ
DATABASE_URL=postgres://postgres:ваш_пароль@db:5432/docuflow_db

# Настройки Домена
ALLOWED_HOSTS=ваш-домен.tj,ваш-ip-сервера
CSRF_TRUSTED_ORIGINS=https://ваш-домен.tj

# Настройки OnlyOffice (Критично!)
# Должен быть публичный URL, по которому браузер сможет найти OnlyOffice
ONLYOFFICE_SERVER_URL=https://ваш-домен.tj/onlyoffice/
VERIFICATION_DOMAIN=https://ваш-домен.tj

# MinIO
MINIO_STORAGE_ENDPOINT=minio:9000
MINIO_STORAGE_ACCESS_KEY=minioadmin
MINIO_STORAGE_SECRET_KEY=minioadmin
MINIO_STORAGE_USE_HTTPS=False
MINIO_STORAGE_MEDIA_BUCKET_NAME=media
```

---

## 3. Настройка Nginx (Reverse Proxy)
Чтобы домен "смотрел" на Docker-контейнеры, установите Nginx:
```bash
sudo apt update
sudo apt install nginx -y
```

Создайте конфиг `/etc/nginx/sites-available/docuflow`:
```nginx
server {
    listen 80;
    server_name ваш-домен.tj;

    # Django (основной сайт)
    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    # OnlyOffice
    location /onlyoffice/ {
        # Перенаправляем на порт OnlyOffice
        proxy_pass http://localhost:8080/;
        proxy_set_header Host $host;
    }

    # MinIO Console (по желанию)
    location /minio/ {
        proxy_pass http://localhost:9001/;
    }
}
```
Активируйте конфиг:
```bash
sudo ln -s /etc/nginx/sites-available/docuflow /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

---

## 4. Запуск проекта
Просто запустите Docker Compose:
```bash
docker-compose up --build -d
```
Docker сам поднимет базу данных, MinIO и веб-сервер.

---

## Что будет с базой данных?
Поскольку в `docker-compose.yml` описан сервис `db`, база данных будет развернута автоматически внутри Docker. Все данные будут храниться в Volume `postgres_data`, поэтому они **не пропадут** при перезагрузке контейнеров.

### Как перенести данные с локального ПК на сервер:
1. Создайте дамп на локальном ПК:
   ```bash
   docker exec docuflow-db-1 pg_dump -U postgres docuflow_db > backup.sql
   ```
2. Перенесите `backup.sql` на сервер.
3. Восстановите на сервере:
   ```bash
   cat backup.sql | docker exec -i docuflow-db-1 psql -U postgres -d docuflow_db
   ```

> [!IMPORTANT]
> Не забудьте настроить SSL (HTTPS) через Certbot (`sudo apt install certbot python3-certbot-nginx`). OnlyOffice может работать нестабильно через незащищенный HTTP в режиме продакшена.
