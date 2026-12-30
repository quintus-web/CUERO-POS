# Jirani Pay — Bookshop POS

## Backend
- Django 5.2 + DRF, PostgreSQL (SQLite fallback for dev).
- Run: `python manage.py migrate && python manage.py seed && python manage.py runserver`
- Admin: admin / admin123

## Frontend
- Vite + React + TS + Tailwind.
- Run: `cd frontend && npm install && npm run dev`
- API proxied to http://127.0.0.1:8000

## Tests
- `python manage.py test`
- Frontend: `npm run build`
