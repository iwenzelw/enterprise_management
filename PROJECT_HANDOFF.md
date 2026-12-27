# Памятка по проекту «Управление предприятием» (enterprise_management)

Актуально на: **27.12.2026** | Текущая ветка Git: **`feature/tabel-t13`**

---

## 1. Правила разработки и работы в чате (читать перед стартом!)

1. **Формат ответов:** выдавать инструкции **строго по 1 файлу (или 1 компактному блоку) за шаг**, чтобы сообщения не обрезались и легко проверялись.
2. **Комментарии в коде:** ко всем модулям, классам, методам и шаблонам писать понятные комментарии на русском языке.
3. **Чистая архитектура (разделение слоёв):**
   - Вся бизнес-логика, формулы расчёта и валидация живут в `services.py` (`finance/services.py`, `scheduling/services.py`).
   - Контроллеры (`web_ui/views/*.py`) **не содержат расчётов** — только принимают запрос, проверяют доступ (`scoping` / `permissions`), вызывают сервис и отдают результат в шаблон.
   - Вся логика выбора иконок статусов/ролей сотрудников сосредоточена в одном месте: `application/web_ui/icons.py`.
4. **Разделение фронтенда:**
   - Никаких inline-стилей (`style="..."`) и встроенных `<script>` внутри HTML.
   - Стили разделены по смыслу в `application/static/css/`, скрипты — в `application/static/js/`, повторяющиеся куски разметки вынесены в `templates/*/includes/_*.html`.
5. **Разделение зон ответственности:**
   - **Рабочая область (`/work/`):** Табель Т-13, Сотрудники (только просмотр/справочник), Выплаты ЗП.
   - **Административная область (`/manage/`):** Организация, Кадры и штат (приём, перевод, смена статуса, увольнение), Пользователи и права.
6. **Валидация и безопасность:** строго проверять числа (через `Decimal`, без букв, в пределах лимита `99999999.99`), даты и обрезать длину строк (`[:255]`, `[:2000]`).

---

## 2. Понятная структура проекта

```text
enterprise_management/
├── PROJECT_HANDOFF.md                  # Эта памятка-справочник
├── README.md                           # Общее описание архитектуры
└── application/
    ├── manage.py
    ├── enterprise_management/
    │   └── settings.py                 # Настройки, AUTH_USER_MODEL='accounts.User', CurrentUserMiddleware
    ├── core/                           # Фундамент системы
    │   ├── models.py                   # TimeStampedModel, SoftDeleteModel, AuditMixin, Company
    │   ├── audit.py                    # ContextVar для хранения текущего пользователя запроса
    │   ├── middleware.py               # CurrentUserMiddleware (автозаполнение created_by / updated_by)
    │   └── utils.py                    # round_money, parse_period, parse_bool
    ├── accounts/                       # Учётные записи и множественные роли
    │   └── models.py                   # User (roles: JSON-список ролей), UserRole
    ├── organization/                   # Организационная структура
    │   └── models.py                   # Department (подразделение), ObjectUnit (объект)
    ├── access/                         # Права и область видимости (scoping)
    │   ├── models.py                   # Assignment (привязка User к Department или ObjectUnit)
    │   ├── permissions.py              # Permission, ROLE_PERMISSIONS, has_permission()
    │   └── scoping.py                  # scope_departments(), scope_objects(), scope_employees(), scope_schedules()
    ├── employees/                      # Физические сотрудники в штате
    │   └── models.py                   # Employee, EmployeeStatus
    ├── scheduling/                     # Табель Т-13 и производственный календарь
    │   ├── models.py                   # Schedule, WorkEntry, ShiftType, CalendarDay, CalendarDayType
    │   └── services.py                 # Разбор кодов ячеек (8, В, П, Б, ОТ, К, НН), автозаполнение, сохранение матрицы
    ├── finance/                        # Ставки, ведомости с переносом долга, выплаты и подотчёт
    │   ├── models.py                   # PaymentRate, Payment, Payout, PettyCash
    │   └── services.py                 # Расчёт Оклад/Сутки/Час, коэффициенты, перенос долга, выплаты, подотчёт
    ├── web_ui/                         # Веб-интерфейс (контроллеры, иконки, маршруты)
    │   ├── urls.py                     # Маршруты /work/* и /manage/*
    │   ├── icons.py                    # Единый реестр иконок по ролям сотрудника
    │   ├── context_processors.py       # Передача perms_set и current_company во все шаблоны
    │   ├── templatetags/ui_badges.py   # Тег {% employee_role_icon emp %}
    │   └── views/
    │       ├── auth.py                 # Вход, выход, редирект после логина
    │       ├── work_dashboard.py       # Сводка Рабочей области (/work/)
    │       ├── work_schedules.py       # Табель Т-13 (/work/schedules/)
    │       ├── work_employees.py       # Справочник сотрудников (/work/employees/ — только просмотр)
    │       ├── work_finance.py         # Финансы (/work/finance/)
    │       ├── manage_dashboard.py     # Сводка Админ-области (/manage/)
    │       ├── manage_organization.py  # Предприятия, подразделения, объекты (/manage/organization/)
    │       ├── manage_employees.py     # Кадры и штат (/manage/employees/ — приём, перевод, увольнение)
    │       └── manage_users.py         # Пользователи, множественные роли, привязка объектов (/manage/users/)
    ├── templates/
    │   ├── base.html                   # Корневой шаблон (CSS, JS, навбар, сообщения)
    │   ├── includes/                   # _navbar.html, _messages.html, _ui_icon.html, _employee_role_icon.html
    │   ├── accounts/login.html
    │   ├── work/                       # base_work.html, dashboard.html, schedules/, employees/, finance/, includes/
    │   └── manage/                     # base_manage.html, dashboard.html, organization/, employees/, users/, includes/
    └── static/
        ├── css/                        # styles.css, saas_ui.css, main.css, org_structure.css, layout.css, tabel_t13.css
        ├── js/                         # theme.js (светлая/тёмная тема), forms.js (кнопки дат), tabel.js (расчёт Т-13)
        └── img/logo.png
```

---

## 3. Модели и поля базы данных

### `core`
* **`Company`**: `name` (Название), `inn` (ИНН), `is_active` (Активно), `created_at`, `updated_at`.
* **Абстрактные миксины**: `TimeStampedModel` (`created_at`, `updated_at`), `SoftDeleteModel` (`is_deleted`, `deleted_at`, метод `soft_delete()`), `AuditMixin` (`created_by`, `updated_by` — заполняются автоматически через `CurrentUserMiddleware`).

### `accounts`
* **`User` (наследник `AbstractUser`)**:
  * `roles` (JSONField — список активных ролей: `director` Директор, `department_head` Руководитель подразделения, `object_head` Руководитель объекта, `master` Мастер, `accountant` Бухгалтер, `hr` Кадровик, `worker` Работник).
  * `can_access_manage` (BooleanField — явный допуск в `/manage/`).

### `organization`
* **`Department`**: `company` (FK -> Company), `name` (Название), `is_deleted`, `deleted_at`, `created_by`, `updated_by`.
* **`ObjectUnit`**: `department` (FK -> Department), `name` (Название), `address` (Адрес), `is_deleted`, `deleted_at`, `created_by`, `updated_by`.

### `access`
* **`Assignment`**: `user` (FK -> User), `department` (FK -> Department, null), `object_unit` (FK -> ObjectUnit, null). Задаёт область видимости для руководителей отделов/объектов и мастеров.

### `employees`
* **`Employee`**:
  * `tabel_number` (Табельный номер, автогенерация `0001` при создании), `full_name` (ФИО), `position` (Должность).
  * `status` (`working` Работает, `vacation` Отпуск, `sick_leave` Больничный, `waiting` Ожидание объекта).
  * `object_unit` (FK -> ObjectUnit, null), `user` (OneToOne -> User, null), `is_active`, `is_deleted`, `deleted_at`.

### `scheduling`
* **`CalendarDay`**: `date` (Дата), `day_type` (`workday` Рабочий, `weekend` Выходной, `holiday` Праздник, `short_day` Сокращённый), `title` (Название праздника).
* **`Schedule`**: `object_unit` (FK -> ObjectUnit), `period_start`, `period_end`.
* **`WorkEntry`**: `schedule` (FK -> Schedule), `employee` (FK -> Employee), `date`, `hours` (Decimal), `shift` (`day` Дневная, `night` Ночная ×1.2, `overtime` Сверхурочная ×1.5, `holiday_work` Работа в праздник ×2.0, `business_trip` Командировка, `vacation` Отпуск, `sick_leave` Больничный, `absence` Неявка, `day_off` Выходной, `holiday` Праздник), `note`.

### `finance`
* **`PaymentRate`**: `scope_type` (`object_unit` Объект / `employee` Сотрудник), `scope_id`, `rate_type` (`hourly` Почасовая, `daily` Посуточная, `salary` Оклад за месяц), `rate` (Decimal), `valid_from`, `valid_to`.
* **`Payment`** (расчётная ведомость за период): `employee`, `rate`, `period_start`, `period_end`, `carry_over` (Долг/переплата с прошлых периодов), `base_amount` (По табелю), `bonus` (Премия), `deduction` (Удержания), `amount` (Итого начислено за период = `base_amount + bonus - deduction`), `comment`. Свойства: `total_payable`, `paid_amount`, `balance_due`.
* **`Payout`** (фактическая выплата): `payment`, `payout_type` (`advance` Аванс, `salary` Зарплата, `bonus` Премия/межрасчёт), `amount`, `date` (Дата выплаты), `accountant`, `comment`.
* **`PettyCash`** (подотчёт): `employee`, `amount` (Выдано), `issued_at` (Дата выдачи), `spent_amount` (Отчитался по чекам), `reported_at` (Дата отчёта), `is_closed`, `report`, `accountant`. Свойство: `unspent_balance`.

---

## 4. Что уже сделано и на чём остановились

1. **Ядро и права:** настроены множественные роли (`User.roles`), области видимости (`Assignment` + `scoping.py`), автоматический аудит (`CurrentUserMiddleware` + `AuditMixin`).
2. **Дизайн и темы:** перенесены стили и плоские SVG-иконки из `tabelProject`, настроены светлая и тёмная темы (`theme.js`), компактный единый навбар (`_navbar.html`), единый реестр иконок ролей (`web_ui/icons.py`).
3. **Табель Т-13 (`/work/schedules/`):** горизонтальная матрица `1..31` с закреплением левых колонок (`№ | Сотрудник | Таб. №`), подсветкой выходных и кодов (`8`, `В`, `П`, `Б`, `ОТ`, `К`, `НН`), автозаполнением по графику, живым пересчётом итогов «на лету» в `tabel.js` и печатью формы Т-13.
4. **Разделение кадров:** приём, кадровые переводы, смена статуса и увольнение вынесены в Админ-область (`/manage/employees/`), а в Рабочей области (`/work/employees/`) оставлен чистый справочник.
5. **Финансы (`/work/finance/`):** поддержаны 3 вида тарифов (`Почасовая`, `Посуточная`, `Оклад`), переходящий долг с прошлого месяца (`carry_over`), премии, удержания, выплаты (аванс/зарплата с датами) и подотчёт с приёмом отчёта.

---

## 5. План на завтра (что сделать дальше)

1. **Проверить в браузере разделы `/manage/employees/` и `/work/employees/`**, привязать учётные записи к сотрудникам, чтобы в табеле отобразились иконки ролей из `web_ui/icons.py`.
2. **Улучшить экран «Выплаты ЗП» (`/work/finance/`) до компактного табличного вида:**
   - Сделать компактную строку сотрудника с быстрой формой операций прямо в строке (`Аванс`, `Зарплата`, `Премия`, `Удержание`, `Подотчёт: выдача`, `Подотчёт: отчёт`), добавив способ оплаты (**Нал / Б/н**) и учёт галочки **Без НДФЛ**.
3. **Добавить печатный «Расчётный листок (Квиток)»** по сотруднику за месяц (кнопка в списке сотрудников и в ведомости).
4. **Добавить управление производственным календарём праздников/выходных (`CalendarDay`)** в Админ-области (`/manage/organization/`) и настраиваемые коэффициенты (ночные, сверхурочные, праздничные, районный коэффициент).
5. **Финальный этап (после обкатки веба):** REST API (`DRF` + `JWT`) и мобильный интерфейс (React PWA).
