# 🐋 Whale Tracker

Telegram-бот для мониторинга криптовалютных китов. Отслеживает крупные транзакции в реальном времени и отправляет уведомления на русском языке.

## ✨ Возможности

- 📊 **Мониторинг блокчейнов**: Ethereum, BSC (Solana, Arbitrum в планах)
- 🔔 **Мгновенные алерты**: Уведомления о транзакциях > $100K
- 🏷️ **Метки кошельков**: Идентификация бирж, фондов, известных китов
- 🇷🇺 **На русском языке**: Интерфейс и уведомления полностью на русском
- 💰 **Гибкие пороги**: Настройка минимальной суммы для алертов
- 📱 **Telegram-first**: Удобный интерфейс прямо в мессенджере

## 🚀 Быстрый старт

### Требования

- Python 3.11+
- PostgreSQL 14+
- Redis 7+
- Docker & Docker Compose (опционально)

### Установка

1. **Клонируйте репозиторий**
```bash
git clone https://github.com/your-username/whale-tracker.git
cd whale-tracker
```

2. **Создайте виртуальное окружение**
```bash
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# или
.venv\Scripts\activate  # Windows
```

3. **Установите зависимости**
```bash
pip install -r requirements.txt
```

4. **Настройте переменные окружения**
```bash
cp .env.example .env
# Отредактируйте .env и добавьте свои API ключи
```

5. **Запустите базы данных**
```bash
docker-compose up -d postgres redis
```

6. **Запустите бота**
```bash
python -m src.main
```

### Использование Docker

```bash
# Запуск всего стека
docker-compose --profile production up -d

# Просмотр логов
docker-compose logs -f whale-tracker

# Остановка
docker-compose down
```

## ⚙️ Конфигурация

Основные переменные окружения:

| Переменная | Описание | Обязательная |
|------------|----------|--------------|
| `TELEGRAM_BOT_TOKEN` | Токен бота от @BotFather | ✅ |
| `TELEGRAM_CHANNEL_ID` | ID канала для алертов | ✅ |
| `ETHERSCAN_API_KEY` | API ключ Etherscan | ✅ |
| `DATABASE_URL` | URL PostgreSQL | ✅ |
| `REDIS_URL` | URL Redis | ✅ |
| `ALCHEMY_API_KEY` | API ключ Alchemy | ❌ |
| `ALERT_THRESHOLD_PUBLIC` | Порог алертов (USD) | ❌ |

Полный список в файле [.env.example](.env.example).

## 📁 Структура проекта

```
whale-tracker/
├── src/
│   ├── blockchain/     # Работа с блокчейном
│   ├── wallets/        # Метки кошельков
│   ├── alerts/         # Генерация алертов
│   ├── bot/            # Telegram бот
│   ├── database/       # Модели и репозитории
│   ├── cache/          # Redis кеширование
│   └── utils/          # Утилиты
├── data/               # Данные (известные кошельки)
├── tests/              # Тесты
├── scripts/            # Скрипты
└── docker/             # Docker файлы
```

## 🤖 Команды бота

| Команда | Описание |
|---------|----------|
| `/start` | Начало работы |
| `/help` | Справка |
| `/watch <адрес>` | Добавить кошелёк в отслеживание |
| `/unwatch <адрес>` | Удалить кошелёк |
| `/list` | Мои отслеживаемые кошельки |
| `/threshold <сумма>` | Установить порог алертов |
| `/stats` | Статистика |

## 📊 Формат алертов

```
🐋 Кит в движении!

💰 1,250 ETH ($2.5M)
📤 Binance → 🔴 Неизвестный кошелёк
🔗 0x1234...abcd → 0x5678...efgh

⏰ 2 мин назад
🔍 Etherscan | Arkham
```

## 🛠️ Разработка

```bash
# Установка dev зависимостей
pip install -e ".[dev]"

# Запуск тестов
pytest

# Проверка кода
ruff check src/
black src/ --check
mypy src/
```

## 📈 Планы развития

- [ ] **Фаза 2**: Монетизация (подписки Starter/Pro)
- [ ] **Фаза 3**: Аналитика (P&L, Smart Money рейтинг)
- [ ] **Фаза 4**: Новые сети (Solana, Arbitrum, Base)
- [ ] **Фаза 5**: ML-предсказания

## 📝 Лицензия

MIT License - см. [LICENSE](LICENSE)

## 🤝 Контрибьютинг

Pull requests приветствуются! Для крупных изменений сначала откройте issue.

---

Сделано с ❤️ для крипто-комьюнити СНГ

## 📋 Прогресс разработки

### ✅ Спринт 0: Подготовка (ЗАВЕРШЁН)
- [x] Структура проекта
- [x] pyproject.toml и зависимости
- [x] .env.example с переменными
- [x] Логирование (loguru)
- [x] Docker Compose для PostgreSQL + Redis
- [ ] API ключи (Etherscan, Alchemy, Telegram) — *требует действий*
- [ ] Создать Telegram бота — *требует действий*
- [ ] Создать публичный канал — *требует действий*

### ⏳ Следующий: Спринт 1 - Blockchain Listener
