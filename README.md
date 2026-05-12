# Spetsy — backend рейтинга для salebot-бота в канале MAX

HTTP-сервис на FastAPI + PostgreSQL, к которому salebot обращается блоком «API запрос» на ключевых шагах сценария (регистрация пользователя, заявка, отклик, сделка, отзыв, профиль). Публикацию в канал MAX выполняет сам salebot — backend отдаёт готовый текст карточки.

## Быстрый старт

```bash
cp .env.example .env           # задайте длинный API_KEY
docker compose up -d --build   # поднимет postgres + api на :8000
```

Swagger доступен на `http://<host>:8000/docs`. Все эндпоинты требуют заголовок `X-API-Key: <ваш ключ>`.

Локальные тесты без docker:
```bash
python3 -m venv .venv && . .venv/bin/activate
pip install sqlalchemy pytest
pytest tests/test_rating.py tests/test_cards.py
```

## Контракт API

| Метод | Путь | Тело → Ответ |
|---|---|---|
| POST | `/users/upsert` | `{max_user_id, username?, full_name?}` → `{ok, user_id}` |
| POST | `/requests` | `{max_user_id, role, payload}` → `{ok, request_id, card_text}` |
| PATCH | `/requests/{id}/channel_msg` | `{channel_msg_id}` → `{ok}` |
| GET | `/requests/{id}/card` | → `{ok, card_text}` |
| POST | `/responses` | `{request_id, responder_max_id}` → `{ok, response_id, notify_text}` |
| POST | `/deals` | `{request_id, client_max_id, contractor_max_id}` → `{ok, deal_id}` |
| PATCH | `/deals/{id}/complete` | `{}` → `{ok}` |
| POST | `/reviews` | `{deal_id, from_max_id, to_max_id, to_role, stars(1..5), comment?}` → `{ok, new_score}` |
| GET | `/profile/{max_user_id}` | → `{ok, as_client{...}, as_contractor{...}, last_reviews[...], profile_text}` |

`role` / `to_role` — `client` или `contractor`. `payload` заявки:
- client: `{task, budget, deadline, contact}`
- contractor: `{services, experience, prices, contact}`

## Формула рейтинга (по каждой роли независимо)

```
score = 0.7 * ((avg_stars - 1) / 4 * 100)
      + 0.3 * min(100, 2*completed_deals + published_requests + 0.5*responses_cnt)
```

При `reviews_count < 3` → `score = null` и `is_newbie = true` (в карточке «🆕 Новичок»).

## Подключение в salebot

Для каждого шага диалога создайте блок «API запрос»:

**1. На старте (регистрация)**
```
POST https://<домен>/users/upsert
Headers: X-API-Key: <ключ>, Content-Type: application/json
Body: {"max_user_id": "{client.id}", "full_name": "{client.name}"}
```

**2. Публикация заявки (после сбора полей)**
```
POST /requests
Body: {"max_user_id": "{client.id}", "role": "client",
       "payload": {"task": "{vars.task}", "budget": "{vars.budget}",
                   "deadline": "{vars.deadline}", "contact": "{vars.contact}"}}
```
Из ответа положите `card_text` в переменную salebot → следующий шаг «Отправить в канал MAX» отправляет этот текст в канал. После отправки возьмите `message_id` из результата и отправьте `PATCH /requests/{request_id}/channel_msg`.

**3. Отклик (кнопка под карточкой)**
```
POST /responses
Body: {"request_id": {vars.request_id}, "responder_max_id": "{client.id}"}
```
`notify_text` из ответа → отправить в ЛС автору заявки.

**4. Начало сделки (взаимное согласие)**
```
POST /deals
Body: {"request_id": {vars.request_id},
       "client_max_id": "{vars.client_id}", "contractor_max_id": "{vars.contractor_id}"}
```

**5. Завершение сделки** (обе стороны подтвердили)
```
PATCH /deals/{deal_id}/complete
```
После этого salebot запрашивает у каждой стороны звёзды и комментарий.

**6. Сохранение отзыва**
```
POST /reviews
Body: {"deal_id": {vars.deal_id}, "from_max_id": "{client.id}",
       "to_max_id": "{vars.other_id}", "to_role": "contractor",
       "stars": {vars.stars}, "comment": "{vars.comment}"}
```

**7. Профиль (`/profile` в боте)**
```
GET /profile/{client.id}
```
`profile_text` → отправить пользователю.

## Структура проекта

```
app/
  main.py             — FastAPI
  config.py           — .env
  deps.py             — api-key + db session
  db/models.py        — SQLAlchemy модели
  alembic/            — миграции (0001_init)
  schemas/dto.py      — Pydantic DTO
  services/
    rating.py         — формула + recompute(user_id, role)
    cards.py          — render_request_card / render_profile
    repo.py           — upsert/require пользователя
  routers/            — users, requests, responses, deals, reviews, profile
tests/
  test_rating.py      — юнит-тесты формулы
  test_cards.py       — тесты рендера карточек
```

## Уведомления через salebot

Backend сам отправляет уведомления пользователям через salebot (`/api/{SALEBOT_API_KEY}/message`):

- **Новый отклик** → автору заявки: «🔔 Новый отклик на заявку #N от …»
- **Сделка завершена** → обоим участникам: «✅ Сделка завершена. Оставьте отзыв»
- **Получен отзыв** → оценённому пользователю: «📝 Вам оставили отзыв ⭐⭐⭐⭐⭐»

Условие: `SALEBOT_API_KEY` в `.env` заполнен и `max_user_id` в нашей БД совпадает с `client.id` в salebot (если salebot передаст в `POST /users/upsert` значение `#{client.id}` — всё сойдётся).

Если `SALEBOT_API_KEY` пустой — уведомления молча пропускаются, основной поток не ломается.

## Что нужно от владельца бота

- Домен для backend с TLS (salebot требует HTTPS).
- Сохранить `API_KEY` в `.env` и использовать тот же ключ в заголовках запросов из salebot.
- Токен бота MAX и `channel_id` канала — **не добавляйте в репозиторий**; они нужны только salebot'у.
