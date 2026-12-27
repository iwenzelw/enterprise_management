# Система управления предприятием

Django + DRF каркас: предприятие → подразделения → объекты → сотрудники,
роли и скоуп доступа (`access`), график работы (`scheduling`), финансы (`finance`).

> Отображаемое имя проекта: **Система управления предприятием**.
> Технический пакет настроек: `enterprise_management` (`enterprise_management.settings`).

## Запуск

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
python manage.py makemigrations core accounts organization employees access scheduling finance
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Админка: http://127.0.0.1:8000/admin/  (заголовок — «Система управления предприятием»)
API-пример: http://127.0.0.1:8000/api/schedules/

## Структура проекта

```
enterprise_management/          # пакет настроек проекта
├── settings.py                 # DJANGO_SETTINGS_MODULE = enterprise_management.settings
├── urls.py                     # ROOT_URLCONF = enterprise_management.urls
├── wsgi.py
└── asgi.py

core/          # Company + абстракции (TimeStampedModel, SoftDeleteModel, AuditMixin)
accounts/      # кастомный User + UserRole
organization/  # Department, ObjectUnit
employees/     # Employee
access/        # Assignment (скоуп), permissions.py, scoping.py, services.py
scheduling/    # Schedule, WorkEntry + пример ViewSet
finance/       # PaymentRate, Payment, Payout, PettyCash
manage.py
requirements.txt
.env.example
```

## Слои и правила импорта

```
┌────────────────────────────────────────────┐
│  Домен: scheduling, finance                │  ← зависят от employees/organization
├────────────────────────────────────────────┤
│  Люди и доступ: employees, access          │
├────────────────────────────────────────────┤
│  Структура и аккаунты: organization, accounts │
├────────────────────────────────────────────┤
│  Фундамент: core (Company + абстракции)    │
└────────────────────────────────────────────┘
```

**Правила:**

1. **Стрелка вниз — можно импортировать, вверх — нет.** `core` не знает о домене.
2. **FK указываем строкой** (`'organization.ObjectUnit'`), пользователь — через
`settings.AUTH_USER_MODEL`. Это снимает проблему циклических импортов.
3. **Бизнес-логика — в `services.py`**, а не в `models`/`views`. Модели тонкие.
4. **Права — только в `access`.** Нигде нет `if user.role == 'director'` —
только `has_permission(user, Permission.X)` и DRF-классы `Can*`.
5. **Фильтрация queryset — только в `access/scoping.py`.** ViewSet вызывает
`scope_*()` в `get_queryset()`.
6. Если приложение разрастётся — превращайте `models.py` в пакет `models/`
с реэкспортом из `models/__init__.py`. Миграции не ломаются.

## Приложения

| Приложение | Что внутри |
|---|---|
| `core` | `Company`, абстракции `TimeStampedModel`, `SoftDeleteModel`, `AuditMixin` |
| `accounts` | `User` (кастомный), `UserRole` |
| `organization` | `Department`, `ObjectUnit` |
| `employees` | `Employee` |
| `access` | `Assignment` (скоуп), `permissions.py`, `scoping.py`, `services.py` |
| `scheduling` | `Schedule`, `WorkEntry`, пример ViewSet |
| `finance` | `PaymentRate`, `Payment`, `Payout`, `PettyCash` |

## Ключевая идея: скоуп — отдельно от роли

- Роль (`User.role`) отвечает **что** можно (permissions).
- Скоуп (`Assignment`) отвечает **над чем** можно (какими подразделениями/объектами).
- Один руководитель может иметь несколько `Assignment` — и подразделения, и объекты.

## Роли и права

| Роль | Permission |
|---|---|
| Директор | `manage_structure`, `manage_users`, `set_rates`, `schedule`, `view_all` |
| Бухгалтер | `payout`, `petty_cash`, `view_all` |
| Рук. подразделения | `schedule` |
| Рук. объекта | `schedule` |
| Мастер | `schedule` |
| Работник | — |

> «Видеть» структуру и людей ограничивает `scoping.py` по `Assignment`.

## Как добавить новый ViewSet с фильтрацией по скоупу

```
from access.scoping import scope_employees

class EmployeeViewSet(viewsets.ModelViewSet):
    serializer_class = EmployeeSerializer

    def get_queryset(self):
        return scope_employees(Employee.objects.all(), self.request.user)
```

## Что осталось реализовать

- □  
Сериализаторы/вьюхи для остальных приложений (по образцу `scheduling/views.py`)
- □  
Тесты `access/scoping.py` и `access/permissions.py`
- □  
Проверка «объект принадлежит скоупу» для операций записи (object-level permission)
- □  
Логин/токены (JWT или Session) и фронт (React)

