# Менеджер паролів

Система обліку робочих паролів з розмежуванням доступу та звільненням працівника в один клік.

- План реалізації: [docs/PLAN.md](docs/PLAN.md)
- Сценарії та користувацькі історії: [docs/USE_CASES.md](docs/USE_CASES.md)
- Зміна паролів через API сервісів: [docs/ROTATION_PROVIDERS.md](docs/ROTATION_PROVIDERS.md)

## Стек

| Частина | Технології |
|---|---|
| Бекенд | Python 3.12, FastAPI, SQLAlchemy 2 (async), Alembic, PostgreSQL 18 |
| Фронтенд | Vue 3, TypeScript, Vite, Pinia, Vue Router, vue-i18n, TanStack Query |
| Інфраструктура | Docker Compose, nginx, GitHub Actions |

## Структура

```
apps/
  backend/    FastAPI API (доменні модулі в src/, тести в tests/)
  frontend/   Vue SPA (features/, components/, layouts/, styles/design-tokens.css)
docs/         план, сценарії, дослідження провайдерів
```

## Запуск у Docker

```bash
cp .env.example .env        # змінити значення CHANGE_ME
docker compose up --build
```

Застосунок буде доступний на http://localhost:8080. API працює за адресою `/api`, перевірити його стан можна через `/api/health`. Документація API (лише для `ENVIRONMENT=local` або `staging`) — `/api/docs`.

Перший адміністратор створюється командою (пароль вводиться інтерактивно, мінімум 12 символів):

```bash
docker compose exec api python -m src.cli create-admin admin "Ім'я Прізвище"
```

### Демонстраційні дані

Для ручного тестування можна завантажити демонстраційних користувачів, джерела з паролями, клієнтів і доступи:

```bash
docker compose exec api python -m src.cli seed
```

Команда працює лише за `ENVIRONMENT=local` або `testing`. Повторний запуск безпечний: наявні записи пропускаються. Усі демо-акаунти мають пароль `demo-password-2026`.

| Логін | Роль | Стан |
|---|---|---|
| `demo.admin`, `andrii.melnyk` | Адміністратор | Активний |
| `ivan.petrenko`, `mariia.shevchenko` та ще 5 | Користувач | Активний |
| `nataliia.moroz` | Користувач | Активний, має змінити пароль під час входу |
| `serhii.savchenko`, `kateryna.rudenko` | Користувач | Заблокований |
| `viktor.polishchuk` | Користувач | Звільнений |

Щоб побачити інтерфейс користувача, увійдіть як `ivan.petrenko`: він має доступ до паролів напряму й через клієнта «ТОВ «Сонячна ферма»» (пароль Facebook — обома шляхами). `oleh.bondarenko` має доступ лише через клієнтів, `mariia.shevchenko` — лише напряму.

### Логотип

Інтерфейс використовує офіційний логотип компанії (`apps/frontend/public/brand/xpro.svg`), як і застосунок Tasks. Якщо файл недоступний, замість логотипа показується текст «Xpro».

## Локальна розробка

Базу даних можна запустити окремо командою `docker compose up db`. Вона доступна на `localhost:5433`; порт змінюється змінною `DB_PORT`.

**Бекенд**

```bash
cd apps/backend
python -m venv .venv
.venv/Scripts/activate      # Windows; на Linux/macOS: source .venv/bin/activate
pip install -r requirements/dev.txt
alembic upgrade head
uvicorn src.main:app --reload
```

`DATABASE_URL` для локального запуску має вказувати на `localhost:5433`, а не на `db:5432`.

**Фронтенд**

```bash
cd apps/frontend
npm install
npm run dev                 # http://localhost:5173, /api проксіюється на :8000
```

## Перевірки

| | Бекенд (`apps/backend/`) | Фронтенд (`apps/frontend/`) |
|---|---|---|
| Лінтер | `ruff check src tests alembic` | `npm run lint` |
| Форматування | `ruff format src tests alembic` | — |
| Типи | `mypy` | `npm run type-check` |
| Тести | `pytest --cov` | `npm test` |

Тести бекенду працюють зі справжнім PostgreSQL. Вони щоразу перестворюють базу з `TEST_DATABASE_URL` і застосовують міграції. Для бази з Docker Compose:

```bash
TEST_DATABASE_URL=postgresql+asyncpg://pm:<POSTGRES_PASSWORD>@localhost:5433/pm_test pytest --cov
```

Наскрізні тести (Playwright) проходять звільнення працівника від початку до кінця в справжньому браузері проти запущеного Docker Compose із завантаженими демо-даними. Тести самі створюють потрібні записи й прибирають їх після себе:

```bash
cd apps/frontend
npx playwright install chromium   # один раз
npm run test:e2e
```
