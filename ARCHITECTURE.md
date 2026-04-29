# Документация проекта: Backend рекомендательной системы управления аудиторным фондом

---

## 1. Что это за проект

Это серверная часть (backend) рекомендательной системы для диспетчеров университета. Система помогает:

- хранить расписание занятий в виде матрицы «аудитория × время»;
- фиксировать инциденты (ремонт, аварии, мероприятия), из-за которых аудитории временно недоступны;
- **автоматически** предлагать оптимальные варианты переноса занятий в свободные аудитории (венгерский алгоритм);
- поддерживать спецсценарии: разделение группы на две соседние аудитории, рокировку групп, отложенный перенос, отмену по преподавателю;
- бронировать аудитории под внеучебные мероприятия.

Стек: **Python 3.12 + FastAPI + SQLAlchemy 2.0 (async) + PostgreSQL + Alembic + Pydantic v2 + scipy**.

---

## 2. Дерево файлов с пояснениями

```
backend/
│
├── .env                        # Текущие настройки окружения (не коммитить!)
├── .env.example                # Шаблон настроек — копировать в .env и менять
├── pyproject.toml              # Описание пакета, зависимости, настройки pytest
├── Dockerfile                  # Сборка Docker-образа backend
├── docker-compose.yml          # PostgreSQL + backend для запуска через Docker
├── alembic.ini                 # Конфиг Alembic (путь к миграциям, URL БД)
│
├── alembic/                    # Система миграций БД
│   ├── env.py                  # Связка Alembic с SQLAlchemy-моделями и async
│   ├── script.py.mako          # Шаблон генерации новых миграций
│   └── versions/
│       └── f4d2de2fba43_initial.py  # Первая миграция — создание всех таблиц
│
├── app/                        # Основной код приложения
│   ├── main.py                 # Точка входа: создаёт FastAPI-приложение,
│   │                           #   подключает роутеры, health-check, обработку ошибок
│   │
│   ├── core/                   # Инфраструктурные модули
│   │   ├── config.py           # Чтение настроек из .env через pydantic-settings
│   │   │                       #   (DATABASE_URL, ADMIN_TOKEN, веса стоимости, …)
│   │   ├── security.py         # Проверка Bearer-токена (Authorization: Bearer <token>)
│   │   └── logging.py          # Настройка structlog — JSON-логи в stdout
│   │
│   ├── config/                 # Конфигурация алгоритмов
│   │   └── assignment_weights.py  # Все веса функции стоимости и штрафы:
│   │                              #   BUILDING_PENALTY, FLOOR_PENALTY, TYPE_PENALTY,
│   │                              #   SPLIT_PENALTY, SWAP_PENALTY и т.д.
│   │
│   ├── db/                     # Слой базы данных
│   │   ├── base.py             # Базовый класс для всех моделей (DeclarativeBase),
│   │   │                       #   единый MetaData с соглашениями имён индексов
│   │   ├── session.py          # Создание async-engine и генератор сессий
│   │   │                       #   (get_session — подставляется в Depends)
│   │   └── models/             # SQLAlchemy-модели (одна таблица = один файл)
│   │       ├── classroom.py    # Classroom — аудитория (number, building, floor,
│   │       │                       #   capacity, room_type, equipment, needs_review)
│   │       │   + parse_classroom_number() — парсер номера: "А-321" → building="А",
│   │       │       floor=3 (с учётом BUILDING_FLOOR_DIGITS для многоэтажных корпусов)
│   │       ├── group.py        # Group — учебная группа (code, student_count)
│   │       ├── teacher.py      # Teacher — преподаватель (full_name, normalized_name)
│   │       │   + normalize_name() — для поиска без учёта регистра
│   │       ├── discipline.py   # Discipline — дисциплина (name, required_equipment)
│   │       ├── lesson.py       # LessonTemplate — шаблон занятия (из ical: uid, rrule,
│   │       │                       #   pair_number, day_of_week, discipline_id, …)
│   │       │   LessonTemplateTeacher — M:N шаблон ↔ преподаватель
│   │       │   LessonTemplateGroup — M:N шаблон ↔ группа
│   │       │   LessonInstance — конкретный экземпляр занятия на определённую дату
│   │       │   (classroom_id, status, incident_id, original_classroom_id, …)
│   │       │   LessonType enum: lecture / practice / lab
│   │       │   LessonStatus enum: scheduled / cancelled / moved / awaiting_reschedule
│   │       ├── incident.py     # Incident — инцидент (reason, starts_at, ends_at,
│   │       │                       #   status: active/resolved/cancelled)
│   │       │   IncidentClassroom — M:N инцидент ↔ аудитория
│   │       ├── booking.py      # Booking — бронь аудитории (date, pair_numbers,
│   │       │                       #   title, organizer, status: draft/confirmed,
│   │       │                       #   expires_at — TTL для черновиков)
│   │       └── changelog.py    # ChangeLog — журнал изменений
│   │                               #   (entity_type, action, payload_before/after)
│   │
│   ├── schemas/                # Pydantic-схемы — валидация запросов и ответов API
│   │   ├── classroom.py        # ClassroomCreate / ClassroomUpdate / ClassroomRead
│   │   ├── group.py            # GroupRead / GroupUpdate
│   │   ├── teacher.py          # TeacherRead
│   │   ├── discipline.py       # DisciplineRead
│   │   ├── lesson.py           # LessonInstanceRead / LessonInstanceDetailRead
│   │   │                       #   LessonCancelRequest / LessonMoveRequest
│   │   │                       #   CancelByTeacherRequest / ReschedulePendingRequest
│   │   ├── incident.py         # IncidentCreate / IncidentRead / IncidentPreview
│   │   │                       #   IncidentApplyRequest
│   │   ├── booking.py          # BookingCreate / BookingRead / BookingSuggestRequest
│   │   │                       #   BookingSuggestResult / BookingConflictError
│   │   ├── recommendation.py   # RecommendationRequest / RecommendationResult
│   │   │                       #   ApplyRecommendationsRequest / CostBreakdownItem
│   │   │                       #   AlternativeAssignment
│   │   ├── schedule.py         # ScheduleGridResponse / DayInfo / Cell / CellLesson
│   │   │                       #   PairSlot / ClassroomInfo
│   │   └── changelog.py        # ChangeLogRead
│   │
│   ├── services/               # Бизнес-логика (ядро системы)
│   │   ├── ical_importer.py    # Импорт расписания из iCalendar:
│   │   │                       #   - парсинг SUMMARY → дисциплина, тип, преподаватели
│   │   │                       #   - маппинг DTSTART → номер пары (с допуском ±5 мин)
│   │   │                       #   - создание/обновление шаблонов, справочников
│   │   ├── materializer.py     # Развёртка rrule → конкретные даты (LessonInstance)
│   │   │                       #   на N недель вперёд, с сохранением ручных изменений
│   │   ├── candidates.py       # Фильтрация кандидатов (hard constraints):
│   │   │                       #   - свободна ли аудитория в слоте
│   │   │                       #   - совместимость по типу (матрица)
│   │   │                       #   - вместимость (с TOLERANCE 10%)
│   │   │                       #   - проверка броней и инцидентов
│   │   ├── cost.py             # Функция стоимости (soft constraints):
│   │   │                       #   6 компонент с весами → итоговый cost
│   │   │                       #   + объяснение (breakdown) для каждой рекомендации
│   │   ├── recommender.py      # Ядро: венгерский алгоритм (scipy)
│   │   │                       #   - строит матрицу стоимостей
│   │   │                       #   - дополняет фиктивными столбцами (NO_ASSIGNMENT_COST)
│   │   │                       #   - возвращает рекомендации с breakdown + alternatives
│   │   ├── split.py            # Сценарий A: разделение на две соседние аудитории
│   │   │                       #   - определение «соседства» (тот же корпус, этаж,
│   │   │                       #     номер отличается ≤ NEIGHBOR_DISTANCE)
│   │   │                       #   - только для practice/lab, capacity > MIN_SPLIT_CAPACITY
│   │   ├── swap.py             # Сценарий B: рокировка — поменять местами
│   │   │                       #   большое занятие и маленькое в большой аудитории
│   │   ├── incidents.py        # Создание/превью/закрытие/отмена инцидентов
│   │   │                       #   + поиск пострадавших занятий по дате и аудитории
│   │   ├── bookings.py         # Бронирование: suggest, create, draft+reschedule,
│   │   │                       #   confirm, delete
│   │   ├── lessons.py          # Действия с занятиями: cancel, restore, move,
│   │   │                       #   cancel_by_teacher, apply_assignment
│   │   └── changelog.py        # Запись в журнал, чтение с фильтрами, откат
│   │
│   └── api/                    # HTTP-эндпоинты
│       ├── deps.py             # Зависимости FastAPI: get_db (сессия БД),
│       │                       #   verify_admin_token (проверка токена)
│       └── v1/                 # Версия API v1 (префикс /api/v1)
│           ├── schedule.py     # GET /schedule/grid — матрица расписания
│           │                       # GET /schedule/lessons — список с фильтрами
│           │                       # GET /schedule/lessons/{id} — одно занятие
│           ├── classrooms.py   # CRUD аудиторий: GET/POST/PATCH/DELETE /classrooms
│           ├── directories.py  # Справочники: GET /groups, PATCH /groups/{id},
│           │                       # GET /teachers (с поиском), GET /disciplines
│           ├── incidents.py    # Инциденты: POST /preview, POST /, recommendations,
│           │                       # apply, resolve, delete, GET список
│           ├── lessons.py      # Занятия: cancel, restore, move, cancel-by-teacher,
│           │                       # reschedule-pending
│           ├── recommendations.py  # POST /recommendations, POST /recommendations/apply
│           │                           # (с Idempotency-Key)
│           ├── bookings.py     # Бронирование: suggest, create, with-reschedule,
│           │                       # confirm, delete, список
│           ├── admin.py        # Админ: import ical, materialize, stats, revert
│           └── changelog.py    # GET /changelog — журнал с пагинацией и фильтрами
│
└── tests/                      # Unit-тесты (50 штук, не требуют PostgreSQL)
    ├── pytest.ini               # Настройки pytest (asyncio_mode=auto)
    ├── test_ical_parser.py      # Парсер ical: SUMMARY, маппинг времени в пару
    ├── test_classroom_parser.py # Парсер номера аудитории (А-321 → building, floor)
    ├── test_candidates.py       # Совместимость типов (practice/lab/lecture)
    ├── test_cost.py             # Каждый компонент функции стоимости отдельно
    ├── test_hungarian.py        # Венгерский алгоритм: 3×3, no-assignment, прямоуг.
    ├── test_split.py            # Определение соседних аудиторий
    ├── test_teacher.py          # Нормализация ФИО преподавателя
    ├── test_pair_slots.py       # Корректность сетки пар
    └── test_weights.py          # Все веса > 0, SWAP > SPLIT, BUILDING > TYPE
```

---

## 3. Архитектура: как всё связано

```
Запрос (HTTP)
    │
    ▼
┌─────────────────────────────────────┐
│  api/v1/*.py   — роутеры (FastAPI)  │  Принимают запрос, валидируют через schemas
│  + deps.py     — DI-зависимости     │  Подставляют db-сессию, проверяют токен
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│  services/*.py  — бизнес-логика     │  Вся логика живёт здесь
│  recommender.py — ядро (алгоритм)   │  Роутеры только вызывают сервисы
│  cost.py        — функция стоимости │
│  candidates.py  — фильтрация        │
│  split/swap     — спецсценарии     │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│  db/models/*.py — SQLAlchemy-модели │  Описание таблиц БД
│  db/session.py  — async-engine      │  Пул соединений с PostgreSQL
│  db/base.py     — DeclarativeBase   │
└──────────────┬──────────────────────┘
               │
               ▼
        ┌──────────────┐
        │  PostgreSQL  │
        └──────────────┘
```

**Поток данных при создании инцидента:**

1. `POST /api/v1/incidents` → роутер `incidents.py`
2. Роутер валидирует тело через `IncidentCreate` (schema)
3. Вызывает `services/incidents.py::create_incident()`
4. Сервис создаёт запись в таблице `incident`, ищет пострадавшие занятия
5. Через SQLAlchemy (async) пишет в PostgreSQL
6. Возвращает `IncidentRead` (schema)

---

## 4. Swagger UI: http://127.0.0.1:8000/docs

Swagger — это автоматически сгенерированная интерактивная документация API.
FastAPI создаёт её из ваших Pydantic-схем и типов аргументов роутеров.
Каждый блок в Swagger — отдельный роутер (группа эндпоинтов).

### 4.1. Авторизация

Вверху справа — кнопка **Authorize**. Введите токен (из `.env`, по умолчанию `mysecrettoken`).
После этого все защищённые эндпоинты будут автоматически отправлять этот токен.
**Без токена** работают только чтение расписания и health-check, остальные вернут 401.

---

### 4.2. Каждый блок в Swagger

#### `schedule` — Расписание

| Эндпоинт | Метод | Токен | Что делает |
|---|---|---|---|
| `/api/v1/schedule/grid` | GET | нет | Матрица расписания — основная视图. Параметры: `date_from`, `date_to`, опц. `building`, `classroom_ids`. Возвращает дни × аудитории × пары с занятиями/инцидентами/брони |
| `/api/v1/schedule/lessons` | GET | нет | Список занятий с фильтрами по дате, паре, аудитории, статусу, преподавателю, группе |
| `/api/v1/schedule/lessons/{id}` | GET | нет | Одно занятие с полной информацией (дисциплина, тип, преподаватели, группы, аудитория) |

#### `classrooms` — Аудитории

| Эндпоинт | Метод | Токен | Что делает |
|---|---|---|---|
| `/api/v1/classrooms` | GET | нет | Список аудиторий с фильтрами по корпусу/этажу/типу/needs_review |
| `/api/v1/classrooms/{id}` | GET | нет | Одна аудитория |
| `/api/v1/classrooms` | POST | да | Создать аудиторию. Из номера автоматически извлекаются building и floor |
| `/api/v1/classrooms/{id}` | PATCH | да | Обновить вместимость, тип, оборудование, флаг needs_review |
| `/api/v1/classrooms/{id}` | DELETE | да | Удалить (только если нет связанных занятий и броней) |

#### `directories` — Справочники

| Эндпоинт | Метод | Токен | Что делает |
|---|---|---|---|
| `/api/v1/groups` | GET | нет | Список групп |
| `/api/v1/groups/{id}` | PATCH | да | Обновить student_count у группы |
| `/api/v1/teachers` | GET | нет | Список преподавателей, опц. параметр `search` — поиск по ФИО |
| `/api/v1/disciplines` | GET | нет | Список дисциплин |

#### `incidents` — Инциденты

| Эндпоинт | Метод | Токен | Что делает |
|---|---|---|---|
| `/api/v1/incidents` | GET | нет | Список инцидентов (фильтр по status) |
| `/api/v1/incidents/preview` | POST | да | **Предварительный просмотр** — показывает, какие занятия попадут под инцидент, но НЕ создаёт его |
| `/api/v1/incidents` | POST | да | Создать инцидент, пометить пострадавшие занятия |
| `/api/v1/incidents/{id}/recommendations` | POST | да | Получить рекомендации по переносу для всех пострадавших занятий инцидента |
| `/api/v1/incidents/{id}/apply` | POST | да | Применить подтверждённые рекомендации (перенести занятия) |
| `/api/v1/incidents/{id}/resolve` | PATCH | да | Закрыть инцидент |
| `/api/v1/incidents/{id}` | DELETE | да | Отменить инцидент (вернуть занятия в исходное состояние) |

**Типичный сценарий работы с инцидентом:**
1. `preview` → диспетчер видит, сколько занятий затронуто
2. `POST /incidents` → инцидент создан, занятия помечены
3. `{id}/recommendations` → система предлагает аудитории для переноса
4. Диспетчер подтверждает → `{id}/apply` → занятия перенесены

#### `lessons` — Занятия (ручные действия)

| Эндпоинт | Метод | Токен | Что делает |
|---|---|---|---|
| `/api/v1/lessons/{id}/cancel` | POST | да | Отменить занятие. `mode`: `cancel_only` или `cancel_and_mark_for_reschedule` (отложенный перенос) |
| `/api/v1/lessons/{id}/restore` | POST | да | Восстановить отменённое занятие |
| `/api/v1/lessons/{id}/move` | POST | да | Ручной перенос в конкретную аудиторию (с проверкой, что она свободна) |
| `/api/v1/lessons/cancel-by-teacher` | POST | да | Массовая отмена по teacher_id + диапазон дат (например, «болезнь») |
| `/api/v1/lessons/reschedule-pending` | POST | да | Подбор аудиторий для занятий в статусе `awaiting_reschedule`. Сначала венгерский, затем split/swap для оставшихся |

#### `recommendations` — Рекомендации (ядро)

| Эндпоинт | Метод | Токен | Что делает |
|---|---|---|---|
| `/api/v1/recommendations` | POST | да | Универсальный запрос рекомендаций для списка lesson_ids. Возвращает: assignment_type (direct/split/swap/none), suggested_classroom_id, breakdown стоимости, top-3 альтернативы |
| `/api/v1/recommendations/apply` | POST | да | Применить подтверждённые рекомендации. Атомарно в одной транзакции. Поддерживает `Idempotency-Key` — повторный запрос с тем же ключом не применяет дважды |

#### `bookings` — Бронирование

| Эндпоинт | Метод | Токен | Что делает |
|---|---|---|---|
| `/api/v1/bookings` | GET | нет | Список броней |
| `/api/v1/bookings/suggest` | POST | да | **Сценарий A**: подобрать аудитории под требования (вместимость, тип, дата, пары). Возвращает top-10 свободных аудиторий ранжированных по стоимости |
| `/api/v1/bookings` | POST | да | **Сценарий B**: создать бронь в конкретной аудитории. Если свободна → 201. Если занята → 409 с описанием конфликтов |
| `/api/v1/bookings/with-reschedule` | POST | да | Создать черновик брони + рекомендации по переносу конфликтующих занятий |
| `/api/v1/bookings/{draft_id}/confirm` | POST | да | Подтвердить черновик: применить переносы + активировать бронь (атомарно). При конфликте — откат |
| `/api/v1/bookings/{id}` | DELETE | да | Отменить бронь |

#### `admin` — Администрирование

| Эндпоинт | Метод | Токен | Что делает |
|---|---|---|---|
| `/api/v1/admin/import/ical` | POST | да | Импорт расписания из ical (по списку групп или все из GROUP_CODES) + автоматериализация |
| `/api/v1/admin/materialize` | POST | да | Форсировать материализацию — создать LessonInstance на N недель вперёд |
| `/api/v1/admin/stats` | GET | да | Базовая статистика: кол-во аудиторий, групп, занятий, инцидентов, броней |
| `/api/v1/admin/changelog/{id}/revert` | POST | да | Откатить изменение из журнала (пока только для lesson_instance) |

#### `changelog` — Журнал изменений

| Эндпоинт | Метод | Токен | Что делает |
|---|---|---|---|
| `/api/v1/changelog` | GET | нет | Журнал изменений с пагинацией и фильтрами по entity_type, entity_id, action |

#### `health` — Проверка живости

| Эндпоинт | Метод | Токен | Что делает |
|---|---|---|---|
| `/health` | GET | нет | Возвращает `{"status": "ok"}` — для мониторинга/Docker healthcheck |

---

## 5. Pydantic-схемы (schemas/) — зачем и какие

Схемы — это **контракт между клиентом и сервером**. Они:
1. **Валидируют** входящие данные (если клиент прислал бред — сразу 422)
2. **Сериализуют** исходящие данные (в JSON, без лишних внутренних полей)
3. **Документируют** API в Swagger (именно из них Swagger рисует формы и примеры)

Для каждой сущности обычно 3 схемы:

| Суффикс | Назначение | Когда используется |
|---|---|---|
| `...Create` | Валидация тела POST-запроса | При создании: обязательные поля, значения по умолчанию |
| `...Update` | Валидация тела PATCH-запроса | При обновлении: все поля опциональны (Partial) |
| `...Read` | Формат ответа | При чтении: id, вычисленные поля, `from_attributes=True` |

### Поштучно:

**classroom.py**
- `ClassroomCreate` — number (обязателен), capacity, room_type, equipment
- `ClassroomUpdate` — capacity, room_type, equipment, needs_review (всё опционально)
- `ClassroomRead` — id, number, building, floor (вычислены парсером), capacity, room_type, equipment, needs_review

**group.py**
- `GroupRead` — id, code, student_count
- `GroupUpdate` — student_count

**teacher.py**
- `TeacherRead` — id, full_name, normalized_name

**discipline.py**
- `DisciplineRead` — id, name, required_equipment

**lesson.py**
- `LessonInstanceRead` — базовые поля экземпляра (id, date, pair_number, status, …)
- `LessonInstanceDetailRead` — + дисциплина, тип, преподаватели, группы, номер аудитории
- `LessonCancelRequest` — mode: cancel_only / cancel_and_mark_for_reschedule
- `LessonMoveRequest` — classroom_id
- `CancelByTeacherRequest` — teacher_id, date_from, date_to, comment
- `ReschedulePendingRequest` — lesson_ids (опционально, иначе все awaiting)

**incident.py**
- `IncidentCreate` — reason, description, classroom_ids, starts_at, ends_at
- `IncidentRead` — + id, status, created_at, classroom_ids, affected_lesson_ids
- `IncidentPreview` — affected_lessons (список словарей), classroom_ids
- `IncidentApplyRequest` — assignments (список назначений)

**booking.py**
- `BookingSuggestRequest` — date, pair_numbers, expected_capacity, required_room_type, required_equipment
- `BookingSuggestResult` — classroom_id, number, total_cost, short_reason
- `BookingCreate` — classroom_id (опц.), date, pair_numbers, title, description, organizer, expected_capacity, required_room_type
- `BookingRead` — все поля + status, created_at
- `BookingConflictError` — code, message, conflicts (pair_number + lesson)

**recommendation.py**
- `RecommendationRequest` — lesson_ids
- `RecommendationResult` — lesson_id, assignment_type, suggested_classroom_id, secondary_classroom_id (для split), swap_with_lesson_id (для swap), total_cost, breakdown[], alternatives[]
- `CostBreakdownItem` — factor, value, comment (человекочитаемое объяснение)
- `AlternativeAssignment` — classroom_id, total_cost, short_reason
- `ApplyRecommendationsRequest` — assignments[], idempotency_key

**schedule.py**
- `ScheduleGridResponse` — полная матрица: date_from/to, pair_slots[], classrooms[], days[]
- `PairSlot` — number, start, end (напр. {"number": 1, "start": "09:00", "end": "10:35"})
- `ClassroomInfo` — id, number, capacity, building, floor
- `DayInfo` — date, day_of_week, cells[]
- `Cell` — classroom_id, pair_number, lesson (CellLesson | null), incident, booking
- `CellLesson` — id, discipline, lesson_type, teachers[], groups[], status, was_moved

**changelog.py**
- `ChangeLogRead` — id, created_at, entity_type, entity_id, action, payload_before, payload_after, comment

---

## 6. Как запустить (кратко)

```powershell
# 1. PostgreSQL
docker compose -f D:\diploma\backend\docker-compose.yml up -d postgres

# 2. Миграции (если таблицы не созданы)
D:\diploma\.venv\Scripts\alembic.exe upgrade head

# 3. Сервер
D:\diploma\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000

# 4. Открыть
# http://127.0.0.1:8000/docs

# 5. Тесты (без сервера и БД)
D:\diploma\.venv\Scripts\pytest.exe D:\diploma\backend\tests -v
```
