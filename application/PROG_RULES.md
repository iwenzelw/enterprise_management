# Правила разработки и ревью — «Система управления предприятием»

Свод правил для проекта `enterprise_management` (Django + DRF + React PWA).
Основан на объединении `gemini_prompt.md` и `GEMINI.md`, адаптирован под текущую структуру приложений.

---

## 1. Язык и коммуникация
- Автор проекта — **Вячеслав**.
- Все рассуждения, ответы и комментарии в коде (Python, JS/JSX, TS, HTML, CSS) — **строго на русском**.
- Технические термины и идентификаторы — в оригинале (`select_related`, `useState`, `has_permission`, `ScopeType`).

## 2. Комментарии в коде
- Перед каждой функцией/методом/классом — 1–3 строки: что делает, что принимает, что возвращает.
- Внутри функций — пояснения перед блоками: **«зачем»**, а не «что».
- Не дублировать синтаксис.
- В местах с побочными эффектами (транзакции, `Assignment`, платежи, файлы, кэш) — обязательный комментарий об инвариантах.

## 3. DRY и модульность
- Логика в 2+ местах → выносить в сервис/миксин/утилиту/общий компонент.
- **Права и скоуп — только в `access`** (`permissions.py`, `scoping.py`, `services.py`). Никаких копий проверок во вьюхах.
- **Бизнес-логика — в `services.py`** каждого приложения, модели тонкие.
- **Единые утилиты**: `parse_period`, `parse_bool`, `_round_money` — в `core/utils.py`, использовать везде, не дублировать.
- **Реестры иконок**: `_ui_icon.html` (Django templates) и `AppIcons.jsx` (React). Новая иконка — только через реестр.
- **Переиспользуемые UI-компоненты**: `_month_year_picker.html`, `MonthYearPicker.jsx`, `_payslip_card.html`, `PayslipBody` — единые для системы.
- **FK строкой** (`'organization.ObjectUnit'`), пользователь — `settings.AUTH_USER_MODEL`.
- Разделение приложений по слоям соблюдать: `core` → `accounts`/`organization` → `employees`/`access` → `scheduling`/`finance`. Импорт «вверх» по слоям запрещён.

## 4. Безопасность и честность анализа
- **Без выдумок**: не придумывать поля, эндпоинты, методы, настройки. Чего не хватает — `[ГИПОТЕЗА]` + что нужно для проверки.
- Не ломать публичные API-контракты и стратегии кэширования без явного предупреждения.
- Не скрывать ошибки пустыми `except`/`catch` — логировать или перебрасывать.
- Учитывать секьюрити-инварианты проекта (раздел 12).

## 5. Приоритеты ревью
1. Контракты данных (DRF serializers / Pydantic v2), кэширование (SW, HTTP-кэш), авторизация.
2. Конкурентность, транзакции, утечки ресурсов (сессии, файлы, соединения).
3. Граничные случаи и логика компонентов.

## 6. Python (общий)
- Не использовать изменяемые аргументы по умолчанию.
- Осторожно с late binding в замыканиях и lambda в цикле.
- Не блокировать event loop синхронным I/O.
- Сессии/файлы/соединения — через контекстные менеджеры.
- Только timezone-aware datetime (`django.utils.timezone.now()`), UTC в БД, локаль — в шаблоне.
- Деньги — `Decimal`; округление — только через `_round_money`.

## 7. Django / DRF (под новую структуру)
- N+1: `select_related` / `prefetch_related` осознанно.
- `transaction.atomic` — минимальные границы; побочные эффекты (email, файлы) — вне транзакции.
- CSRF/SameSite/Secure учитывать при standalone PWA.
- **Права**: только `has_permission(user, Permission.X)` и DRF-классы `Can*` из `access/permissions.py`. Никаких `if user.role == 'director'` во вьюхах.
- **Скоуп**: только через `scope_*()` из `access/scoping.py` в `get_queryset()`. Один руководитель может иметь несколько `Assignment` (и подразделения, и объекты).
- **Сериализаторы** не отдают чужие объекты: фильтрация в `get_queryset()` + object-level permission на запись.
- Новые ViewSet — по образцу `scheduling/views.py`: чтение в пределах скоупа, запись — только с соответствующей `Can*` permission.
- Если приложение разрастётся — `models.py` → пакет `models/` с реэкспортом из `models/__init__.py`. Миграции не ломаются.

## 8. React / PWA
- `100dvh` вместо `100vh`, `safe-area-inset`, не полагаться на `100vh` в iOS Safari.
- Клавиатура и фокус на мобильных — проверять поведение.
- Stale closures: актуальные зависимости `useEffect`/`useCallback`.
- Отмена запросов при размонтировании/переключении вкладки (`AbortController`).
- Service Worker:
  - не кэшировать приватные API и 401/403;
  - не залипать на старом `index.html`/чанках — network-first для HTML или версия/хэш в имени;
  - оффлайн-очередь — идемпотентность операций.
- При деплое, меняющем SW/кэш — явно указывать, что нужен сброс кэша.

## 9. Разделение кода, разметки и стилей (ОБЯЗАТЕЛЬНО)
- Никаких `<script>...</script>` и `<style>...</style>` в шаблонах, кроме технически необходимых случаев (передача данных из Django в JS через `json_script`, критичный inline-CSS для первого рендера — но по умолчанию нет).
- Никаких inline `style="..."` и `onclick="..."` в HTML/JSX — стили в CSS, обработчики в JS/React.

**Django templates — подключения:**
- CSS: в `{% block extra_css %}` → `<link rel="stylesheet" href="{% static 'css/tabel.css' %}">`.
- JS: в `{% block extra_js %}` → `<script src="{% static 'js/tabel.js' %}" defer></script>`.
- Данные из Django в JS: `<script id="page-data" type="application/json">{...}</script>` (или `json_script`), чтение из JS; никакой конкатенации строк в inline-скрипте.

**Раскладка файлов (под новую структуру):**
- `static/css/` — по файлу на область: `common.css`, `tabel.css`, `finance.css`, `employees.css`, `access.css`.
- `static/js/` — по файлу на область: `common.js`, `tabel.js`, `finance.js`, `employees.js`, `access.js`.
- Имена — единообразно (`snake_case`), без ручной минификации.

**React:**
- Стили — Tailwind-классы или отдельные CSS-модули/файлы; inline `style={{}}` — только для динамики, которую нельзя выразить классом.
- Обработчики — только React-пропсы; `addEventListener` на `document` — только с очисткой в `useEffect` cleanup.

**XSS:** запрещено `innerHTML` для пользовательских данных — только `textContent` / `createElement` / React-экранирование.

## 10. Диагностика и логи
- Дамп — компактный, в `~/Desktop/*.txt`, без `venv`, `migrations`, `staticfiles`, `pwa_app`, `*.sqlite3`.
- Логи и дампы не коммитить.
- Секреты — только в `.env`, не в коде и не в репозитории.

## 11. Формат ответа при ревью
- **Root Cause**: суть и слой (1–3 предложения).
- **Находки** (от критичных к минорным): `[Файл:строка/функция]` — что ломается, сценарий воспроизведения, статус (`ФАКТ` / `ГИПОТЕЗА`).
- **Патч**: минимальное исправление с комментариями; пометить, если нужен сброс SW-кэша или обновление схемы/миграция.
- **Проверка**: `pytest`, `curl`, `Vitest` или шаги воспроизведения.

## 12. Утверждённые решения по безопасности (под новую модель)
- **Руководитель объекта** (`object_head`): только просмотр ведомости выплат по своим объектам — `can_view_payments=True`, `can_manage_payments=False`.
- **Вносить/удалять выплаты, премии, менять НДФЛ** — только `director`, `accountant`, `admin` (`can_manage_payments=True`). В новой модели: `Permission.SET_RATES` (директор) и `Permission.PAYOUT` / `Permission.PETTY_CASH` (бухгалтер) — разделены, не смешивать.
- **Пароли**: существующий пароль не показывать; при создании карточки — задаём, при редактировании — «оставьте пустым, чтобы не менять».
- **Тестовые учётки** — `~/Desktop/test_accounts.txt`, пароль `Test12345!` (не в репозитории).
- **Руководитель объекта** определяется по фактическому `Assignment(scope_type='object_unit')`; в старой терминологии — `WorkObject.manager == emp`.
- **Смена роли** (`User.role`) — только `director` (`Permission.MANAGE_USERS`) и `admin`. Руководитель не может менять себе объект/отдел/роль.
- **Атомарные permissions** (новые): `can_manage_work_object` → `Permission.MANAGE_STRUCTURE`, `can_view_rates` → чтение `PaymentRate`, `can_view_payments` / `can_manage_payments` → разделение `Permission.SET_RATES` и `Permission.PAYOUT`.

## 13. Площадки и ветки (под новый проект)
- macOS: `~/Documents/dev_env/enterprise_management`, разработка в `feature/...` → `master`.
- PythonAnywhere: `~/enterprise_management`, деплой — `git fetch --all && git reset --hard origin/master` + `collectstatic --noinput --clear` + Reload.
- Боевой ноутбук: `tabel@192.168.0.103` (IP оставить, если инфраструктура та же).
- Перед началом этапа — снять дамп (`sec_stageN_dump.txt`) на Desktop.
