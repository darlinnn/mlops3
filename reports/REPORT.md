# Отчёт по ДЗ 3

**Эксплуатация LLM-агента поддержки: RAG, память и инструменты**

**Автор:** Дарья Линник  
**Проект:** NimbusDesk Support Agent  
**Репозиторий:** https://github.com/darlinnn/mlops3  
**Дата:** 12.12.2026

**Статус работы:** частичная реализация требований задания.

## Использование генеративного искусственного интеллекта

При подготовке решения использовался ChatGPT в качестве вспомогательного инструмента 

Интеграция компонентов, настройка окружения, развёртывание приложения, запуск тестов и проверка полученных результатов выполнялись автором работы.

ChatGPT использовался как инструмент разработки. В качестве непосредственно используемой агентом языковой модели применяется `openai/gpt-oss-20b` через Groq API.

# 1. Запуск и воспроизведение

## 1.1. Цель работы

Целью работы является разработка и развёртывание LLM-агента поддержки вымышленного сервиса совместной работы NimbusDesk.

Агент должен отвечать на вопросы пользователей на основании документации, получать актуальную информацию через бизнес-инструменты, учитывать историю диалогов и семантическую память, обеспечивать изоляцию данных пользователей и организаций и корректно обрабатывать ошибки внешних сервисов.

Отдельное внимание уделяется воспроизводимости результатов, безопасности, надёжности и измерению качества работы агента.

## 1.2. Архитектура решения

Решение состоит из следующих компонентов:

- Agent Loop — управление взаимодействием с LLM и выполнение инструментов.
- LLM Client — взаимодействие с внешним провайдером языковой модели.
- Tool Registry — регистрация, валидация и контролируемое выполнение инструментов.
- RAG — подготовка документации, вычисление embeddings и поиск релевантных документов.
- Business Tools API — отдельный HTTP-сервис, предоставляющий актуальные бизнес-данные.
- Conversation Service — управление историей диалогов и состояниями пользовательских запросов.
- Semantic Memory — постоянная версионируемая пользовательская память.
- PostgreSQL и pgvector — постоянное хранение документации, embeddings, бизнес-данных, истории и памяти.
- Retry Policy — обработка временных ошибок LLM-провайдера.

Общая схема взаимодействия:

```text
                    User
                      |
                      v
              Conversation Service
                /              \
               /                \
      Conversation History    Semantic Memory
               |                |
               +-------+--------+
                       |
                       v
                   Agent Loop
                       |
                       v
                   LLM Client
                       |
                       v
             Groq / GPT-OSS-20B
                       |
                   Tool Calls
                       |
                       v
                  Tool Registry
                   /        \
                  /          \
        PostgresRetriever   HTTP Tools Client
                |                |
                |                v
                |        Business Tools API
                |                |
                +-------+--------+
                        |
                        v
                 PostgreSQL 17
                    pgvector
```

Business Tools API является отдельным HTTP-сервисом. Агент получает актуальные бизнес-данные через HTTP-вызовы, а не через непосредственное выполнение SQL-запросов к бизнес-таблицам.

На текущем этапе бизнес-данные и данные агента размещены в одном экземпляре PostgreSQL с логическим разделением таблиц и схем. Полное разделение привилегий пользователей базы данных пока не реализовано.

## 1.3. Используемые технологии

| Компонент | Технология |
|---|---|
| Язык программирования | Python 3.12.7 |
| API Framework | FastAPI |
| Асинхронное выполнение | asyncio |
| HTTP Client | httpx |
| LLM SDK | OpenAI Python SDK |
| LLM Provider | Groq |
| LLM | openai/gpt-oss-20b |
| Embedding model | intfloat/multilingual-e5-small |
| Размерность embeddings | 384 |
| База данных | PostgreSQL 17 |
| Векторное хранилище | pgvector 1.0.0 |
| PostgreSQL Driver | psycopg |
| Валидация | Pydantic |
| Конфигурация | pydantic-settings |
| Управление зависимостями | uv |
| Тестирование | pytest |
| Контейнеризация | Docker Compose |

Зависимости приложения зафиксированы в `pyproject.toml` и `uv.lock`.

## 1.4. Окружение разработки и выполнения

Разработка выполнялась локально под Windows с использованием PyCharm.

Для развёртывания PostgreSQL и выполнения интеграционных тестов использовался удалённый сервер Vast.ai.

| Параметр | Значение |
|---|---|
| ОС | Ubuntu 22.04.5 LTS |
| CPU | 3 |
| RAM | 24 GiB |
| GPU | NVIDIA RTX 3060 |
| GPU memory | 12 GB |
| Docker | 28.1.1 |
| Docker Compose | 2.35.1 |
| Python | 3.12.7 |
| PostgreSQL | 17 |
| pgvector | 1.0.0 |

Embedding-модель использовалась в CPU-режиме.

Генерация ответов выполнялась внешним LLM-провайдером Groq. Локальное развёртывание генеративной модели на GPU не требовалось.

## 1.5. Получение исходного кода

```bash
git clone https://github.com/darlinnn/mlops3.git
cd mlops3
```

Для доступа к закрытому репозиторию требуется авторизация GitHub.

Для воспроизведения конкретного состояния проекта необходимо зафиксировать используемый commit:

```bash
git rev-parse HEAD
git log -1 --oneline
```

## 1.6. Установка зависимостей

На машине должны быть установлены Git, Docker и Docker Compose.

Установка uv:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

При необходимости:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

Установка Python:

```bash
uv python install 3.12.7
```

Установка зафиксированных зависимостей:

```bash
uv sync --locked --python 3.12.7
```

Под Windows для локального запуска тестов использовалась команда:

```powershell
python -m uv run pytest -v
```

## 1.7. Настройка окружения

Создание файла конфигурации:

```bash
cp .env.example .env
chmod 600 .env
```

В `.env` необходимо указать значения следующих переменных:

```dotenv
POSTGRES_PASSWORD=<postgres_password>
DATABASE_URL=postgresql://nimbus:<postgres_password>@127.0.0.1:5432/nimbusdesk

TOKEN_ALICE=<alice_token>
TOKEN_ANTON=<anton_token>
TOKEN_OLGA=<olga_token>
TOKEN_BORIS=<boris_token>

TOOLS_WRITE_TOKEN=<internal_write_token>

LLM_API_KEY=<groq_api_key>
```

Для генерации случайных токенов может использоваться:

```bash
openssl rand -hex 32
```

Токены пользователей должны быть различными.

Основные параметры приложения:

```dotenv
EMBEDDING_MODEL=intfloat/multilingual-e5-small
RETRIEVAL_TOP_K=5

LLM_BASE_URL=https://api.groq.com/openai/v1
LLM_MODEL=openai/gpt-oss-20b

LLM_TIMEOUT_SEC=30
LLM_MAX_OUTPUT_TOKENS=1024

LLM_MAX_RETRIES=2
LLM_RETRY_BASE_DELAY_SEC=1
LLM_RETRY_MAX_DELAY_SEC=60

TOOLS_BASE_URL=http://127.0.0.1:8001
TOOLS_TIMEOUT_SEC=10

AGENT_MAX_STEPS=6
AGENT_MAX_TOOL_CALLS=10
AGENT_MAX_REPEATED_CALLS=2
AGENT_TIMEOUT_SEC=90

CONVERSATION_HISTORY_LIMIT=20
MEMORY_TOP_K=3
MEMORY_MAX_TEXT_LENGTH=2000

ENABLE_FAULT_INJECTION=false
```

Настоящие токены, пароли и API keys не включаются в Git-репозиторий.

Файл `.env.example` содержит шаблон конфигурации.

## 1.8. Запуск PostgreSQL

Используется Docker-образ:

```text
pgvector/pgvector:1.0.0-pg17
```

Запуск базы данных:

```bash
docker compose up -d postgres
```

Проверка:

```bash
docker compose ps
```

Ожидаемое состояние:

```text
SERVICE    STATUS
postgres   Up (healthy)
```

Проверка расширения pgvector:

```bash
docker compose exec -T postgres \
    psql -U nimbus -d nimbusdesk \
    -c "SELECT extversion FROM pg_extension WHERE extname = 'vector';"
```

База данных использует постоянный Docker volume.

При обычной остановке контейнера или приложения данные сохраняются.

## 1.9. Инициализация схемы базы данных

SQL-скрипты находятся в каталоге `db/`.

| Файл | Назначение |
|---|---|
| db/init.sql | Расширение pgvector и таблица документации |
| db/business.sql | Бизнес-данные |
| db/ticket_idempotency.sql | Идемпотентность создания обращений |
| db/agent_memory.sql | История диалогов и семантическая память |

При создании новой базы SQL-скрипты, подключённые к `docker-entrypoint-initdb.d`, выполняются автоматически.

Для существующей базы новые миграции необходимо применять отдельно.

Миграция идемпотентности:

```bash
docker compose exec -T postgres \
    psql -U nimbus -d nimbusdesk \
    -v ON_ERROR_STOP=1 \
    < db/ticket_idempotency.sql
```

Миграция памяти:

```bash
docker compose exec -T postgres \
    psql -U nimbus -d nimbusdesk \
    -v ON_ERROR_STOP=1 \
    < db/agent_memory.sql
```

Проверка таблиц памяти:

```bash
docker compose exec -T postgres \
    psql -U nimbus -d nimbusdesk \
    -c '\dt agent.*'
```

Ожидаются таблицы:

```text
agent.conversations
agent.requests
agent.messages
agent.memory_items
agent.memory_versions
```

## 1.10. Загрузка исходных данных

Загрузка документации:

```bash
uv run python -m scripts.seed_knowledge
```

Скрипт загружает документы, выполняет chunking, вычисляет embeddings и сохраняет результаты в PostgreSQL.

Загрузка бизнес-данных:

```bash
uv run python -m scripts.seed_business
```

Бизнес-данные включают организации, пользователей, тарифы, квоты, состояния сервисов и исходные обращения.

Повторный запуск `seed_knowledge` заменяет индекс документации транзакционно, не создавая дубликаты.

Повторный запуск `seed_business` сохраняет ранее созданные обращения.

Проверка количества документов:

```bash
docker compose exec -T postgres \
    psql -U nimbus -d nimbusdesk \
    -c "SELECT status, COUNT(*) FROM knowledge_chunks GROUP BY status;"
```

Для исходного корпуса ожидаются:

| Статус | Количество |
|---|---:|
| current | 22 |
| obsolete | 5 |
| Всего | 27 |

## 1.11. Запуск Business Tools API

В отдельном терминале:

```bash
uv run uvicorn tools_service.main:app \
    --host 127.0.0.1 \
    --port 8001
```

Проверка:

```bash
curl -sS http://127.0.0.1:8001/health
```

Проверка HTTP-клиента:

```bash
uv run python -m scripts.test_tools_client
```

## 1.12. Запуск API агента

В отдельном терминале:

```bash
uv run uvicorn app.main:app \
    --host 127.0.0.1 \
    --port 8080
```

Проверка:

```bash
curl -sS http://127.0.0.1:8080/health
```

На текущем этапе публичный API агента содержит health endpoint