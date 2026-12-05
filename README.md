# HRM — Персоналды басқарудың ақпараттық жүйесі

СӨЖ №15, **10-нұсқа**. Пән: «DevOps қолданбалы аспектілері».
Орындаған: Оразбай Мадияр.

Қызметкерлерді, бөлімдер мен лауазымдарды есепке алатын REST API + DevOps инфрақұрылымы.

## Архитектура

```
 Пайдаланушы ──HTTP:8000──▶ ┌────────────────────┐   backend (internal)   ┌──────────────────┐
  (127.0.0.1)               │ app (Flask+Gunicorn)│ ─────────────────────▶ │ db (PostgreSQL 16)│
                            │ user: appuser       │        5432            │ volume: pgdata    │
                            │ /health, /api/*     │                        └──────────────────┘
                            └────────────────────┘
       frontend network             ▲ docker logs / docker stats / status.sh
```

| Құрамдас | Технология |
|---|---|
| Код | Python 3.12, Flask 3.1, Gunicorn |
| ДҚ | PostgreSQL 16.6 (тест — SQLite) |
| Контейнер | Docker (multi-stage, non-root), Docker Compose |
| CI/CD | GitHub Actions: flake8 → pytest → gitleaks → docker build → smoke-тест |
| Скрипттер | deploy.sh, status.sh, backup.sh, restore.sh, security_audit.sh, crash_test.sh |

## Деректер моделі

`departments(id, name)` — `positions(id, title, salary)` — `employees(id, full_name, email, hire_date, department_id → departments, position_id → positions)`

## API

| Әдіс | Жол | Сипаттама |
|---|---|---|
| GET | /health | Қосымша мен ДҚ күйі (200 / 503) |
| GET/POST | /api/departments | Бөлімдер |
| GET/POST | /api/positions | Лауазымдар (жалақы > 0) |
| GET/POST | /api/employees[?department_id=] | Қызметкерлер |
| DELETE | /api/employees/{id} | Жұмыстан шығару |
| GET | /api/stats | Бөлім бойынша қызметкерлер саны |

## Іске қосу

```bash
cp .env.example .env          # парольді өзгертіңіз
./scripts/deploy.sh           # build + up + health-check
./scripts/status.sh           # күй, ресурстар, қателер
```

Мысал:
```bash
curl -X POST localhost:8000/api/departments -H 'Content-Type: application/json' -d '{"name":"IT"}'
curl -X POST localhost:8000/api/positions -H 'Content-Type: application/json' -d '{"title":"Developer","salary":450000}'
curl -X POST localhost:8000/api/employees -H 'Content-Type: application/json' \
  -d '{"full_name":"Айгерім Серікова","email":"aigerim@hrm.kz","department_id":1,"position_id":1}'
curl localhost:8000/api/employees
```

## Тестілеу (жергілікті)

```bash
pip install -r requirements-dev.txt
flake8 app tests && pytest -v
```

## Резервтік көшіру және қалпына келтіру

```bash
./scripts/backup.sh                         # backups/hrm_YYYYMMDD_HHMMSS.sql.gz
./scripts/restore.sh backups/hrm_....sql.gz # қалпына келтіру + тексеру
# Cron: 0 2 * * * /opt/hrm-devops/scripts/backup.sh
```

## Мониторинг

```bash
docker compose logs -f app
docker compose logs app | grep ERROR
docker stats --no-stream
./scripts/crash_test.sh       # ДҚ апатын модельдеу
```

## Қауіпсіздік (DevSecOps)

- Құпиялар `.env` ішінде, `.env` — `.gitignore`-да; үлгі — `.env.example`.
- CI-да gitleaks құпия сканері.
- Контейнер `appuser` (uid 10001) атынан, root емес.
- ДҚ `internal` желіде, порты сыртқа ашылмайды; app порты тек `127.0.0.1`.
- Жады 256MB, CPU 0.5 шектеуі.
- Тексеру: `./scripts/security_audit.sh`.

## Git тармақталуы

`main` — тұрақты нұсқа; `feature/*` — жаңа функциялар, PR арқылы `main`-ге біріктіріледі.
