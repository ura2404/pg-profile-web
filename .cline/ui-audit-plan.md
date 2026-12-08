# Ревизия UI (AWR web) — отчёт и план исправлений

Дата: 2026-05-11. Статус: **план утверждается** (акт-режим включён, правки UI не начаты).
Scope: `web/templates/*.twig`, `web/templates/lib/*.twig`, `web/res/*.js`, `web/res/lib/*.js`,
`web/res/main.css`, `web/server.py`, `web/models/*`, `web/ajax/*`, контракты БД (`db/create/scripts/create.sql`).

## Подтверждённые рабочие контракты (проверено)

- `/ajax/<имя>` без `.py` нормализуется в `server.py` — вызов `urx-clear` (`/ajax/samplesr`) работает.
- `urx_take_sample` → `{status:1, data:<count>}` — `$samples.text(response.data)` корректен.
- `urx_get_servers` → `{paging, data, problems}` — все поля `servers.twig` на месте.
- `tasksg` → `{server_id, tasks}` — совпадает с `tasks.twig`.
- `connstrc.py`: host/port зафиксированы из env.sh, клиентская строка connstr разрешена — согласовано с JS.
- Tailwind загружается локально (`web/res/tailwind-5.48.0.js`), CDN не нужен.
- Экранирование данных из БД в целом корректное (autoescape), кроме `| safe` на `created` в `samples.twig`.

## P0 — ломает сценарий

**1. Ссылка «Снимки» со страницы серверов битая.**
`servers.twig` (форматтер `server`): `links.update({'samples': home + '/samples?server_id=' ~ server_id})` —
переменной `server_id` в контексте страницы нет (она есть только в строках `tr`). Jinja подставляет пусто →
клик по имени сервера ведёт на `/samples?server_id=` → `samples.py`: `int('')` → `ValueError` →
`print_error` печатает JSON, а `server.py` отдаёт его как `text/html` со статусом 200 → пользователь видит
сырой JSON вместо страницы.
**Fix:** в форматтере `~ tr.server_id` + в `samples.py` защитный парсинг (`''`/мусор → `-1`).
**Статус (Фаза 1):** проверено — `servers.twig` уже использует `tr.server_id` (шаблонная часть исправлена,
вероятно, в коммите `026f63a`); `samples.py` исправлен: `parse_query()`/`to_int()` с защитным разбором
`server_id`/`page`/`size` (+5 тестов).

## P1 — UX, контракты, компоненты

1. **Мёртвая подсветка строк + невалидные классы** — `row_highlight` в `samples.twig`:
   `bg-{{ trColors[tr['baseline']] }}-50`. Уточнено: БД отдаёт `coalesce(bl.bln::text,'')` (число строкой
   `'1'..'N'`), ключи `'1'–'7'` совпадают, но `'olive'` — не цвет Tailwind (подсветка мертва), а при N>7
   получается мусорный класс `bg--50`. Динамическая конкатенация классов нарушает правило.
   **Статус (Фаза 1):** исправлено — карта полных классов (olive→orange) + нейтральный fallback.
2. **`samples.js`: строковое сравнение ID снимков** (`sample_id > samples[0]`) — от 10 снимков диапазон/выбор
   подсвечиваются неверно. **Fix:** `Number()`.
3. **Мёртвые пункты меню** `urx-group`/`urx-ungroup` (samples): включаются по условию, но обработчиков нет —
   клик ничего не делает. Решение: удалить или реализовать.
4. **Модальное окно «Расписание»:** при ошибке AJAX только `console.log` → модалка висит со спиннером
   бесконечно. Нужен error-state (сообщение + закрыть).
5. **Нет empty-state:** макрос `table.twig` без `{% else %}` — при пустой выборке «Показано от 0 до 0 из 0» +
   пустая таблица (все три страницы).
6. **Ошибка модели = JSON вместо HTML-страницы** (повторяющаяся проблема P0): при сбое БД/параметров
   пользователь видит `{"status": -1, ...}` в браузере. Нужна простая HTML-страница ошибки.
7. **Лишний пустой `<button class="ui-button-submit">`** виден в теле модалок (`form_server`, `tasks.twig`) —
   нужен `hidden`.
8. **a11y:** инпуты `tasks.twig` без `<label>`; у кнопок/пунктов меню/пагинации нет `focus-visible:ring-2`;
   `×` в шапке модалки без `aria-label`; у модалки нет `role="dialog"`.
9. **`delete window.Urx.Esc.remove(id)`** в `modal.js`/`menu.js` — no-op (регистрации ESC/click-хендлеров
   утекают при каждом открытии). Должно быть `window.Urx.Esc.remove(id)`.
10. **`| safe`** на `created` в `samples.twig` — против правила, значение обычная строка; убрать.
11. **`common.twig`:** нет `<meta charset="utf-8">`; невалидный класс `bg-gray-10` (фон контейнера не
    действует); `<title>Web control</title>` у всех страниц одинаковый.
12. **Security (вне UI, но важно):** `create.sql` строка 664 — dblink с захардкоженными
    `host=10.116.41.204 ... user=postgres password=postgres`.

## P2 — мёртвый код и полировка

| # | Находка |
|---|---|
| 1 | `web/res/lib.js` — нигде не загружается (старый `Modal3`, `alert('clearContent')`, debug `console.log`) → удалить |
| 2 | `src.twig` — мокап с хардкод-IP, не маршрутизируется → удалить |
| 3 | `home.twig` + `home.py` — не маршрутизируются; `main.js` отсутствует (404), «Настройки» не открывается (нет хендлера `.js-dropdown-toggle`), мёртвые href `#edit/#reboot/#logs/#delete`, эмодзи вместо SVG |
| 4 | `lib/empty.twig` — невалидный неиспользуемый макрос `{% macro () %}` |
| 5 | `table.twig`: опечатка `data-columb`; в class-ветке `id.partition(...)` вместо `tag` (неопределённая переменная) |
| 6 | `paging.twig`: `aria-current="page"` у всех page-ссылок (только у текущей); disabled prev/next — `<button>` без `disabled`; мёртвые commented-блоки |
| 7 | `button.twig`: `buttonLink` стартует с `href="#" target="_blank"`; commented gear-1 svg; дубль doc-комментария; система неактивных `_`-префиксных классов — либо убрать, либо оживить |
| 8 | `servers.twig`: опечатка «Cнимки» (латинская C); placeholder с реальным `password=postgres`; бейдж «Отключён» без цвета (`_text-red-700 _bg-red-50` отключены) — визуально неотличим от нейтрального |
| 9 | `tasks.twig`: произвольные `w-[32px]` ×2; опечатка «Еxpression» (латинская x); невалидный `_hover:bg-gray-70/70` |
| 10 | `servers.js`: дубли `{server_id, server_id}` ×4, `{connstr, connstr}`; дубль ключей `highlight`/`unhighlight` в валидаторе (первый мёртвый); commented-блоки |
| 11 | `samples.js`: 27-строчный commented switch; неиспользуемые `ismax`/`total`; ключ `server_id` пишется скаляром, читается через `getArrayValue` (работает «по случайности») |
| 12 | `breadcrumbs.twig`: мёртвый commented-блок «Настройки» с эмодзи (строки 63–95) |
| 13 | `models/samples.py`: дублирующий парсинг `page` (строки 71–78) |
| 14 | `Button.resetStatus`: ре-энэйбл через 1500 мс даже при живом запросе (окно double-click при медленной проверке connstr) |
| 15 | `journal.twig`: `w-96` для колонки info — очень широкая (полировка) |

## План исправлений (фазы)

### Фаза 1 — P0 + контракты (поведение)
1. `servers.twig`: ссылка на снимки через `tr.server_id`.
2. `samples.py`: защитный `int` для `server_id`/`page`/`size` (мусор → дефолт).
3. `samples.twig`: переписать `row_highlight` (маппинг полных классов по `baseline`, без конкатенации);
   убрать `| safe` у `created`; убрать мёртвые пункты group/ungroup из меню.
4. `samples.js`: числовое сравнение ID; удалить group/ungroup-логику.
5. `servers.js`: error-state модалки «Расписание» (сообщение + закрыть).
6. `lib/modal.js` + `lib/menu.js`: `window.Urx.Esc.remove(id)`.
7. Обновить/добавить тесты (ссылка с `server_id`, defensive-парсинг, рендер empty-данных) → запуск
   `pytest` (сейчас 30 passed).

### Фаза 2 — P1 (UI/UX-компоненты)
1. Empty-state в `table.twig` (макрос `empty.twig`: иконка + текст) для servers/samples/journal.
2. HTML-страница ошибки для моделей (`error.twig`) вместо JSON-тела.
3. `common.twig`: `charset`, `bg-gray-10`→`bg-gray-50`, `<title>` блоком (по страницам).
4. `hidden` у кнопок `ui-button-submit` (servers.twig, tasks.twig).
5. `tasks.twig`: `<label>` для инпутов, опечатки, `w-[32px]`→стандартная шкала.
6. `focus-visible` состояния: кнопки `actionButton`/`urx-*`, пункты меню, пагинация
   (`disabled` у неактивных prev/next).
7. Модалка: `aria-label` у `×`, `role="dialog" aria-modal="true"`.

### Фаза 3 — P2 (чистка)
1. Удалить `res/lib.js`, `src.twig`, `lib/empty.twig`; решить судьбу `home.twig`/`home.py`.
2. Опечатки и мёртвый код: `table.twig`, `paging.twig` (aria-current, disabled-кнопки, commented-блоки),
   `button.twig`, `breadcrumbs.twig`, `servers.js`, `samples.js`, `samples.py`.
3. `data-columb` → `data-column`.
4. Решение по цвету бейджа «Отключён».

### Отдельно (DB-слой, не UI)
Убрать хардкод dblink-учётных данных из `create.sql` (перенести в `profile.urx_config`) — отдельной задачей.

## Решения, ожидающие подтверждения пользователя

1. **`home.twig` + `home.py`** — удалить (мокап, `main.js` отсутствует) или оставить как dev-инструмент
   (тогда переписывать)?
2. **Пункты «Сгруппировать/Разгруппировать»** в меню снимков — удалить или реализовать?
3. **Бейдж «Отключён»** — оставить нейтральным или дать серый цвет (напр. `bg-gray-200 text-gray-600`)?

## Порядок работ

После одобрения: `.cline/progress.md` обновлён → Фаза 1 → тесты → Фаза 2 → тесты → Фаза 3 → тесты →
коммит (отдельный на фазу).

---

## Статус Фазы 1 — выполнена (тесты: 35 passed)

- `samples.py`: `to_int()`/`parse_query()` — защитный разбор `server_id`/`page`/`size` (page ≥ 1).
- `samples.twig`: карта полных классов подсветки (olive→orange, fallback нейтральный); `| safe` → `| escape`
  на `created`; удалены мёртвые пункты меню `urx-group`/`urx-ungroup` (разделители перенумерованы).
- `samples.js`: числовое сравнение ID снимков (`Number()`, хранение числами); удалена group/ungroup-логика.
- `servers.js`: error-state модалки «Расписание» (закрытие + alert вместо `console.log`).
- `lib/modal.js`, `lib/menu.js`: `window.Urx.Esc.remove(id)` вместо `delete ...remove(id)` (фикс утечки).
- Тесты: +5 (`parse_query`, рендер `row_highlight`, меню без group, ESC-реестр, error-state расписания).
- **Важная находка Фазы 1:** модели создают `Environment(loader=...)` **без `autoescape`** → весь вывод не
  экранируется. Нужное решение в Фазе 2: включить autoescape и починить заранее построенные HTML-метки
  (например, `status_label` в `servers.twig`) либо явный `| escape` в опасных местах.
- P0 (шаблонная часть) проверен как уже исправленный: `servers.twig` использует `tr.server_id`.
- Репозиторий сдвинулся: коммиты `026f63a`/`07f31d9` (после `c433943`) уже содержали доработки
  `server.py`, `cron.py`, `tasksp.py`, `journal.py`, `button.twig`, `button.js`, `lib.js` и сами
  `.cline`-документы. **Перед Фазой 2 все её целевые файлы нужно перечитать в текущем состоянии.**