# Algopack bot for Alerts / OBStats / FUTOI

Готовый стартовый проект на Python для мониторинга сигналов **Algopack Alerts** с подтверждением через **OBStats** и **FUTOI**, логированием в SQLite и уведомлениями в Telegram.

## Что бот делает уже сейчас

- раз в `POLL_INTERVAL_SEC` секунд запрашивает `alerts` по рынкам `eq` и/или `fo` через библиотеку `moexalgo`;
- фильтрует события по твоему `WATCHLIST`;
- пытается определить:
  - тикер;
  - тип сигнала (`volume_spike`, `price_impulse`, `orderbook_imbalance` и т.п.);
  - направление (`up` / `down`);
- подтягивает контекст:
  - `obstats.json` для подтверждения по стакану;
  - `futoi.json` для подтверждения по open interest на фьючерсах;
- считает score;
- пишет все сигналы в SQLite;
- отправляет сильные сигналы в Telegram и/или в консоль.

## Важное ограничение

Я не могу из этой среды проверить твой живой API-ключ и реальные ответы MOEX, поэтому проект сделан **максимально устойчивым к разным схемам JSON**: бот не жёстко завязан на одну конкретную колонку, а ищет поля по нескольким синонимам. Это повышает шанс, что он заработает сразу.

Текущая версия проекта использует официальную библиотеку `moexalgo`: токен из `.env` передаётся в `session.TOKEN`, после чего бот читает `alerts`, `obstats` и `futoi` по рынкам `eq` и `fo`.

## Что тебе нужно сделать вручную

### 1. Вставить API-ключ
Файл:

```text
.env
```

Скопируй `.env.example` в `.env` и вставь свой ключ сюда:

```env
ALGOPACK_API_KEY=Bearer ТВОЙ_КЛЮЧ
```

Где взять ключ: в Datashop / профиле API access после оформления подписки на ALGOPACK. В официальной документации и примерах запросов используется заголовок `Authorization: Bearer <APIKEY>`. citeturn398943search0turn791612view0

### 2. Указать свои тикеры
Файл:

```text
.env
```

Строка:

```env
WATCHLIST=SBER,LKOH,GMKN,VTBR,NLMK,PLZL,YDEX,TRNFP,Si,RI,MX
```

Замени на свои бумаги и фьючерсы.

### 3. Подключить Telegram, если хочешь уведомления на телефон
Файл:

```text
.env
```

Заполни:

```env
TELEGRAM_BOT_TOKEN=...
TELEGRAM_CHAT_ID=...
```

Если не заполнишь, бот всё равно будет работать и печатать сигналы в консоль.

### 4. При необходимости скорректировать порог уведомлений
Файл:

```text
.env
```

Параметр:

```env
MIN_SCORE_TO_NOTIFY=55
```

Если сигналов слишком много — подними до `65` или `70`.
Если слишком мало — снизь до `45`.

## Установка

Сначала создай виртуальное окружение:

```bash
python -m venv .venv
```

Потом обязательно установи зависимости проекта:

```bash
pip install -r requirements.txt
```

Эта команда устанавливает всё, что нужно для:
- запуска бота `python run_bot.py`;
- экспорта сигналов в Excel через `python export_signals.py`;
- локального просмотра сигналов в браузере через `python run_signals_viewer.py`.

### Windows

```bash
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

### Linux / macOS

```bash
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

## Запуск

```bash
python run_bot.py
```

## Что должно получиться после запуска

Бот начнёт каждые 60 секунд:

1. забирать Alerts по рынкам из `MARKETS`;
2. фильтровать их по `WATCHLIST`;
3. строить score;
4. писать всё в `data/signals.db`;
5. отправлять уведомления по сильным сигналам.

## Где смотреть результаты

### Консоль
Если включено:

```env
PRINT_TO_CONSOLE=true
```

### SQLite база
Файл:

```text
data/signals.db
```

Можно открыть через DB Browser for SQLite.

### Экспорт без SQL
Можно выгрузить сигналы в Excel:

```bash
python export_signals.py
```

Файлы будут созданы здесь:

```text
output/exports/signals_export.xlsx
```

Примеры:

```bash
python export_signals.py --limit 500
python export_signals.py --ticker SBER
python export_signals.py --market fo --min-score 60
```

### Локальный просмотр в браузере
Можно открыть сигналы как обычную страницу с фильтрами.

1. Активируй виртуальное окружение.
2. Убедись, что зависимости уже установлены через `pip install -r requirements.txt`.
3. Запусти viewer:

```bash
python run_signals_viewer.py
```

4. После запуска открой адрес, который покажет Streamlit в консоли. Обычно это:

```text
http://localhost:8501
```

5. Оставь терминал открытым, пока пользуешься viewer.
6. Чтобы остановить viewer, нажми `Ctrl+C` в терминале.

Что делает `python run_signals_viewer.py`:
- запускает локальный Streamlit-интерфейс поверх `signals.db`;
- открывает данные из SQLite в виде таблицы с фильтрами;
- позволяет скачать отфильтрованный результат в `.xlsx`.

Во viewer будут доступны:
- фильтр по рынку;
- фильтр по тикеру;
- фильтр по типу сигнала;
- фильтр по confidence;
- диапазон score;
- поиск по тексту сообщения, причинам и raw payload;
- кнопка скачивания отфильтрованного XLSX.

Если в консоли после запуска viewer ты видишь строки вида `Local URL: http://localhost:8501`, это не ошибка. Это адрес локальной страницы, который нужно открыть в браузере.

Пример запроса:

```sql
SELECT event_time, ticker, market, event_type, direction, score, confidence
FROM signals
ORDER BY id DESC
LIMIT 50;
```

## Как интерпретировать сигналы

- `volume_spike + up` — вероятны крупные покупки / импульс вверх;
- `volume_spike + down` — вероятны крупные продажи / давление вниз;
- `price_impulse` без подтверждения стаканом и FUTOI — сигнал слабее;
- если `OBStats` подтверждает направление, score растёт;
- если для фьючерса `FUTOI` подтверждает направление, score ещё выше.

## Если бот не видит ни одного сигнала

Проверь по порядку:

1. верный ли Bearer token в `.env`;
2. есть ли у подписки доступ именно к нужному датасету;
3. правильные ли тикеры в `WATCHLIST`;
4. не слишком ли высокий `MIN_SCORE_TO_NOTIFY`;
5. есть ли вообще события Alerts в текущий момент по выбранным бумагам.

## Если API у тебя возвращает поля в другой схеме

Чаще всего достаточно поправить 2 файла:

```text
algopack_bot/services/normalizer.py
algopack_bot/services/context_builder.py
```

Именно там находятся правила:
- как извлекать `ticker`;
- как понимать `direction`;
- как искать поля для OBStats и FUTOI.

## Что я бы сделал сразу после первого запуска

1. Сначала запусти без Telegram и посмотри, какие сырые сигналы приходят.
2. Потом открой `data/signals.db` и посмотри реальные `raw_json`.
3. После этого при желании можно точнее подстроить:
   - классификацию event_type;
   - score;
   - фильтры по конкретным тикерам.
bot setup