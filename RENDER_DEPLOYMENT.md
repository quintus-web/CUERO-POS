# Render Deployment

## Services
1. PostgreSQL database: jirani-pay-db
2. Web service: jirani-pay-backend (Python)
3. Static site: jirani-pay-frontend

## Backend env vars
- DJANGO_SUPERUSER_USERNAME (e.g. admin)
- DJANGO_SUPERUSER_PASSWORD (choose secure)
- DJANGO_SUPERUSER_EMAIL (optional)
- DEBUG=False
- SECRET_KEY (generated)
- ALLOWED_HOSTS=.onrender.com
- DATABASE_URL (from database)
- CORS_ALLOWED_ORIGINS=https://jirani-pay-frontend.onrender.com
- CORS_ALLOW_ALL_ORIGINS=False

## Frontend env vars
- VITE_API_URL=https://jirani-pay-backend.onrender.com/api

## Build commands
Backend: pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate
Frontend: cd frontend && npm install && npm run build

## Start command
gunicorn config.wsgi:application

## Health check
https://jirani-pay-backend.onrender.com/health/

## Verification
1. Open frontend URL, login with admin/admin123.
2. Add product, complete sale.
3. Check reports summary.
4. Test offline by disabling network and syncing.
