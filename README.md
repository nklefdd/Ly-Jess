<p align="center">
  <img src="frontend/img/brand-logo-orange.png" alt="Логотип Ly-Jess" width="104">
</p>

<h1 align="center">Ly-Jess</h1>

<p align="center"><strong>Онлайн-вітрина зоомагазину</strong></p>

<p align="center">
  <a href="#discord"><img src="https://img.shields.io/badge/Discord-5865F2?style=for-the-badge&amp;logo=discord&amp;logoColor=white" alt="Discord · сповіщення"></a>
  <a href="#rest-api"><img src="https://img.shields.io/badge/%D0%9D%D0%BE%D0%B2%D0%B0_%D0%BF%D0%BE%D1%88%D1%82%D0%B0-CB2828?style=for-the-badge&amp;logo=data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyLjIiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVqb2luPSJyb3VuZCI%2BPHBhdGggZD0iTTggNXYxNG0tMy0zIDMgMyAzLTNtNSAzVjVtLTMgMyAzLTMgMyAzIi8%2BPC9zdmc%2B" alt="Нова пошта · довідник доставки"></a>
  <a href="#що-отримує-розробник-після-клонування"><img src="https://img.shields.io/badge/Cloudflare_R2-A54A0B?style=for-the-badge&amp;logo=cloudflare&amp;logoColor=white" alt="Cloudflare R2 · фото каталогу"></a>
  <a href="#rest-api"><img src="https://img.shields.io/badge/OpenStreetMap-367052?style=for-the-badge&amp;logo=openstreetmap&amp;logoColor=white" alt="OpenStreetMap · карта поштоматів"></a>
  <a href="#звідки-взялися-товари"><img src="https://img.shields.io/badge/SkyService-%D0%B4%D0%B6%D0%B5%D1%80%D0%B5%D0%BB%D0%BE_%D0%B4%D0%B0%D0%BD%D0%B8%D1%85-2F617C?style=for-the-badge&amp;logo=data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyLjIiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVqb2luPSJyb3VuZCI%2BPHJlY3QgeD0iMyIgeT0iNCIgd2lkdGg9IjE4IiBoZWlnaHQ9IjE2IiByeD0iMiIvPjxwYXRoIGQ9Ik0zIDloMThNMyAxNGgxOE0xMCA5djExIi8%2BPC9zdmc%2B" alt="SkyService · джерело частини товарних даних"></a>
</p>

<p align="center">
  <a href="https://github.com/nklefdd/Ly-Jess/actions/workflows/ci.yml"><img src="https://github.com/nklefdd/Ly-Jess/actions/workflows/ci.yml/badge.svg" alt="GitHub Actions CI"></a>
</p>

**Ly-Jess** — навчальний вебпроєкт для зоомагазину в селі Чайки. На сайті можна знайти корм, ласощі чи амуніцію, оформити замовлення та стежити за його статусом у профілі й Discord. Живих тварин можна придбати безпосередньо в магазині.

**780 товарних позицій · 6 категорій · 3 мови інтерфейсу**

[Можливості](#можливості) · [Каталог і фото](#каталог-і-фото) · [Локальний запуск](#локальний-запуск) · [Discord](#discord) · [База даних](#база-даних) · [REST API](#rest-api) · [Безпека](#безпека) · [Тести](#тести) · [Команда](#команда)

## Можливості

| Роль | Що можна зробити |
| --- | --- |
| Відвідувач | Шукати товари за назвою, фільтрувати за категорією, брендом, наявністю й діапазоном цін, сортувати за ціною. На сторінках товарів є нещодавно переглянуті позиції з цього браузера. |
| Покупець | Зареєструватися за телефоном, зберігати обране, редагувати кошик, оформити самовивіз або знайти місто й відділення Нової пошти в довіднику. У профілі можна переглянути історію, скасувати своє замовлення до відправлення та прив’язати Discord. |
| Менеджер | Переглядати всі замовлення й переводити їх до наступного статусу, змінювати ціни, залишки та видимість товарів. Не може видаляти товари, керувати категоріями й користувачами. |
| Адміністратор | Усе, що може менеджер, а також видаляти товари, керувати категоріями та користувачами й призначати ролі через Django Admin або API. |

Вітрина адаптується до мобільних і десктопних екранів. Інтерфейс доступний українською, англійською та спрощеною китайською, у світлій і темній темах.

### Як працює замовлення

Під час оформлення Django ще раз перевіряє доступність товарів. Створення замовлення, фіксація цін, списання залишків і очищення кошика відбуваються в одній транзакції. Якщо оформлення зривається, кошик і залишки зберігаються. Скасування до відправлення повертає товари на склад.

Кожне замовлення має унікальний дев’ятизначний номер. Покупець сплачує при отриманні. Звичайний шлях статусів — **Нове → Підтверджене → Відправлене → Доставлене**. Статус **Скасоване** доступний до відправлення. Для Нової пошти покупець вибирає населений пункт і вказує відділення або поштомат. Вибраний пункт видно перед підтвердженням і в історії замовлень.

## Каталог і фото

### Звідки взялися товари

На початку ми хотіли під’єднати сайт напряму до SkyService, але налаштувати автоматичну синхронізацію не вдалося. Звідти вдалося отримати частину товарних даних у вигляді табличних списків. Ми перетворили їх на JSON і підготували демонстраційний каталог на основі цих списків. **Товарні дані для каталогу не генерували через ШІ.**

У [`data/products.json`](data/products.json) зберігаються категорії, SKU, назви, ціни, початкові залишки та шляхи до фото. Команда `seed_products` імпортує каталог у SQLite й оновлює товар за його SKU. Залишок на складі після продажів зберігається під час повторного імпорту. Для явного скидання залишків до значень каталогу є прапорець `--reset-stock`.

### Від назви товару до фото на сайті

У початкових списках були дані товарів, а фотографії потрібно було знайти окремо. Щоб опрацювати сотні позицій без ручного пошуку кожної картинки, ми зробили два скрипти.

1. [`tools/fetch_images.py`](tools/fetch_images.py) формує пошукові запити за назвою, фасуванням і брендом, завантажує знайдені фото та відсіює однакові файли в межах галереї. Скрипт зберігає до чотирьох зображень на товар і записує шляхи до них у JSON. Перше фото стає обкладинкою картки.
2. [`tools/upload_images.py`](tools/upload_images.py) завантажує підготовлені файли в Cloudflare R2 через S3-сумісний API. Він пропускає файли, які вже є в бакеті. Назви брендів зі шляхами до їхніх логотипів записані в [`data/brand_images.json`](data/brand_images.json). [Документація Cloudflare R2](https://developers.cloudflare.com/r2/get-started/s3/)

```mermaid
flowchart LR
    A["Табличні списки зі SkyService"] --> B["Каталог у JSON"]
    B --> C["Імпорт у SQLite"]
    B --> D["Пошук фото за даними товару"]
    D --> E["Тимчасові локальні файли"]
    E --> F["Завантаження у Cloudflare R2"]
    C --> G["Django REST API формує URL фото"]
    F --> H["Браузер завантажує фото з R2"]
    G --> H
```

### Що отримує розробник після клонування

Фото товарів і логотипи брендів **зберігаються в Cloudflare R2**. Папки `frontend/img/products/` і `frontend/img/brands/` використовуються під час підготовки медіа й виключені з Git. Коли в `IMAGE_BASE_URL` задано публічну адресу бакета, API додає її до шляхів з каталогу, а браузер завантажує фото напряму з R2. Тому в локальній копії працюють уже опубліковані фото без скачування архіву, повторного пошуку або ключів R2. [Публічні бакети Cloudflare R2](https://developers.cloudflare.com/r2/buckets/public-buckets/)

<details>
<summary>Як підготувати та опублікувати нові зображення</summary>

Для завантаження файлів у бакет заповни `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` і `R2_BUCKET` у локальному `.env`.

```powershell
.\.venv\Scripts\python.exe -m pip install ddgs boto3
.\.venv\Scripts\python.exe tools/fetch_images.py
.\.venv\Scripts\python.exe tools/upload_images.py --dry-run
.\.venv\Scripts\python.exe tools/upload_images.py
.\.venv\Scripts\python.exe manage.py seed_products
```

Для логотипів поклади файли в `frontend/img/brands/`, додай шляхи в `data/brand_images.json` і запусти завантаження групи брендів.

```powershell
.\.venv\Scripts\python.exe tools/upload_images.py --group brands --dry-run
.\.venv\Scripts\python.exe tools/upload_images.py --group brands
```

</details>

## Локальний запуск

Потрібен **Python 3.12**, який також використовується в CI. Команди нижче розраховані на Windows PowerShell. Якщо репозиторій уже розпаковано або відкрито у VS Code, починай з другого кроку в його корені.

### 1. Клонувати репозиторій

```powershell
git clone https://github.com/nklefdd/Ly-Jess.git
cd Ly-Jess
```

### 2. Встановити залежності й налаштувати середовище

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```

Відкрий `.env` і встав згенероване значення в `SECRET_KEY`. Для запуску з фото задай `IMAGE_BASE_URL`. Якщо змінні вже є у файлі, онови їхні значення.

```dotenv
SECRET_KEY=<згенероване значення>
IMAGE_BASE_URL=https://pub-10a913bb0fc54130902bbc52ed2459ae.r2.dev
```

Для вітрини, каталогу й оформлення замовлень достатньо цих налаштувань разом із шаблоном `.env.example`. Запуск Discord і завантаження нових фото налаштовуються окремо.

### 3. Запустити Django

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_products
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

`seed_demo` створює демо-акаунти для кожної ролі й три замовлення покупця в різних статусах. Повторний запуск лише оновлює паролі. Пароль за замовчуванням — `LyJess-Demo-2026`, інший можна задати через `--password`.

| Роль | Телефон для входу |
| --- | --- |
| Адміністратор | `+380500000100` |
| Менеджер | `+380500000101` |
| Покупець | `+380500000102` |

Залиш цей термінал відкритим. Перевірити, чи відповідає бекенд, можна за адресою [http://127.0.0.1:8000/api/health](http://127.0.0.1:8000/api/health).

### 4. Запустити вітрину

У другому терміналі з кореня репозиторію виконай:

```powershell
.\.venv\Scripts\python.exe -m http.server 5500 --bind 127.0.0.1 --directory frontend
```

Відкрий [http://127.0.0.1:5500/](http://127.0.0.1:5500/). Для доступу до [Django Admin](http://127.0.0.1:8000/admin/) увійди як `demo_admin` з паролем із `seed_demo` або створи свого адміністратора командою `.\.venv\Scripts\python.exe manage.py createsuperuser`.

| Якщо виникла проблема | Що перевірити |
| --- | --- |
| `SECRET_KEY setting must not be empty` | `SECRET_KEY` заповнено у файлі `.env` саме в цій копії репозиторію. |
| `Invalid truth value: release` | Задай `LYJESS_DEBUG=True` у локальному `.env`. Ця змінна керує режимом Ly-Jess і має пріоритет над загальною `DEBUG`. |
| `no such table` | `migrate` виконано з того самого кореня, з якого запущено Django. Кожна копія має свою SQLite-базу. |
| Каталог порожній | Спочатку перевір `/api/health`, потім виконай `seed_products`. |
| Замість фото видно заглушки | Перевір `IMAGE_BASE_URL`, доступ до інтернету та перезапусти Django після зміни `.env`. |
| PowerShell не знаходить `python.exe` у `.venv` | Перевір, чи термінал відкрито в корені з `manage.py` і чи в цьому корені вже створено `.venv`. |

## Discord

Спочатку ми планували сповіщення у Viber. Із **5 лютого 2024 року** нові чат-боти Viber створюють на комерційних умовах через заявку для бізнес-клієнтів і партнерів. Для навчального проєкту зі звичайними акаунтами ми обрали Discord і реалізували прив’язку профілю та сповіщення там. [Умови створення Viber-ботів](https://help.viber.com/hc/en-us/articles/15247629658525-Bot-commercial-model)

У профілі Ly-Jess покупець створює одноразовий код, який діє **10 хвилин**. У Discord бот має три команди.

| Команда | Дія |
| --- | --- |
| `/link КОД` | Прив’язати Discord до профілю Ly-Jess. |
| `/me` | Перевірити, який акаунт прив’язано. |
| `/unlink` | Відв’язати Discord від профілю. |

Після зміни статусу система надсилає покупцеві з прив’язаним акаунтом приватне повідомлення, наприклад **«Замовлення №312652803: відправлене»**. Сповіщення відправляється після фіксації зміни в базі. Якщо Discord тимчасово недоступний, статус замовлення зберігається.

Для товару без залишку покупець із прив’язаним Discord може натиснути **«Сповістити, коли з’явиться»**. Запущений бот перевіряє доступність щохвилини та закриває підписку після успішного надсилання повідомлення.

Для локального запуску додай у `.env` токен свого бота `DISCORD_BOT_TOKEN` і посилання на Discord-сервер `DISCORD_INVITE_URL`. Додай бота до сервера та в окремому терміналі з кореня проєкту виконай:

```powershell
.\.venv\Scripts\python.exe manage.py run_discord_bot
```

## Архітектура

| Компонент | За що відповідає |
| --- | --- |
| [`frontend/`](frontend/) | HTML, CSS і JavaScript. Вітрина викликає REST API та показує каталог, кошик і особистий кабінет. |
| [`accounts/`](accounts/) | Реєстрація, JWT-аутентифікація, профіль, зміна пароля й доступи. |
| [`catalog/`](catalog/) і [`data/`](data/) | Категорії, товари, бренди, пошук і імпорт каталогу. |
| [`cart/`](cart/), [`favorites/`](favorites/) і [`orders/`](orders/) | Кошик, обране, оформлення, історія та статуси замовлень. |
| [`bot/`](bot/) і [`tools/`](tools/) | Discord-інтеграція та скрипти пошуку і завантаження зображень. |
| [`config/`](config/) | Налаштування Django 5.2, Django REST Framework, Simple JWT і SQLite. |

## База даних

```mermaid
erDiagram
    USER ||--o| CART : "має"
    USER ||--o{ FAVORITE : "зберігає"
    USER ||--o{ ORDER : "оформлює"
    USER ||--o| DISCORD_ACCOUNT : "прив'язує"
    USER ||--o{ STOCK_ALERT : "підписується"
    CATEGORY ||--o{ PRODUCT : "PROTECT"
    CART ||--o{ CART_ITEM : "CASCADE"
    PRODUCT ||--o{ CART_ITEM : "CASCADE"
    PRODUCT ||--o{ FAVORITE : "CASCADE"
    PRODUCT ||--o{ STOCK_ALERT : "CASCADE"
    ORDER ||--|{ ORDER_ITEM : "CASCADE"
    PRODUCT ||--o{ ORDER_ITEM : "PROTECT"

    USER {
        int id PK
        string phone
        string email "unique, null"
        bool is_staff "адміністратор"
        bool is_manager "менеджер"
    }
    CATEGORY {
        int id PK
        string name UK
        string slug UK
    }
    PRODUCT {
        int id PK
        string sku UK
        int category_id FK
        decimal price "не менше 0.01"
        int stock
        json images
        bool is_active
    }
    CART {
        int id PK
        int user_id FK "unique"
    }
    CART_ITEM {
        int id PK
        int cart_id FK
        int product_id FK
        int quantity "не менше 1"
    }
    FAVORITE {
        int id PK
        int user_id FK
        int product_id FK
    }
    ORDER {
        int id PK
        int number UK "9 цифр"
        int user_id FK "SET_NULL"
        string status
        string delivery_method
        decimal total
    }
    ORDER_ITEM {
        int id PK
        int order_id FK
        int product_id FK
        string name "знімок назви"
        decimal price "знімок ціни"
        int quantity
    }
    DISCORD_ACCOUNT {
        int id PK
        int user_id FK "unique"
        string discord_id UK
    }
    STOCK_ALERT {
        int id PK
        int user_id FK
        int product_id FK
    }
```

Пари «кошик + товар», «користувач + товар» в обраному та в підписках на наявність унікальні. Товар, який уже є в замовленні, видалити не можна (`PROTECT`), його можна лише деактивувати. Позиція замовлення зберігає назву й ціну на момент покупки, тому зміни в каталозі не змінюють історію.

## REST API

Інтерактивна документація всіх ендпоінтів (Swagger) — [http://127.0.0.1:8000/api/docs](http://127.0.0.1:8000/api/docs), схема OpenAPI — `/api/schema`. Щоб викликати захищені ендпоінти, отримай токен через `/auth/login` і встав його в **Authorize**.

Базова адреса — `http://127.0.0.1:8000/api`. Шляхи API не мають кінцевого слеша. Для захищених запитів передавай заголовок `Authorization: Bearer <access_token>`.

| Метод | Шлях від `/api` | Призначення |
| --- | --- | --- |
| GET | `/health` | Перевірити доступність API. |
| POST | `/auth/register`, `/auth/login` | Зареєструватися або увійти. Вхід підтримує телефон, ім’я користувача та email. Не більше 10 спроб на хвилину з однієї IP-адреси, далі `429`. |
| POST | `/auth/refresh`, `/auth/logout` | Оновити access-токен або відкликати refresh-токен. |
| GET, PATCH | `/auth/me` | Переглянути або оновити свій профіль. |
| POST | `/auth/change-password` | Змінити пароль і відкликати раніше видані токени. |
| GET | `/users`, `/users/{id}` | Переглянути користувачів як адміністратор. |
| PATCH | `/users/{id}` | Оновити користувача або призначити роль `user`, `manager` чи `admin` як адміністратор. |
| GET | `/brands`, `/categories`, `/products`, `/products/{id}` | Отримати бренди, категорії, каталог або картку товару. |
| POST | `/categories`, `/products` | Створити категорію (адміністратор) або товар (менеджер чи адміністратор). |
| PUT, PATCH, DELETE | `/categories/{id}`, `/products/{id}` | Змінити товар може менеджер або адміністратор. Категорії змінює й видаляє, а товари видаляє лише адміністратор. |
| GET, DELETE | `/cart` | Переглянути або очистити кошик. |
| POST | `/cart/items` | Додати товар або збільшити його кількість. |
| PATCH, DELETE | `/cart/items/{id}` | Змінити кількість або прибрати позицію зі свого кошика. |
| GET, POST | `/favorites` | Переглянути обране або додати товар. |
| DELETE | `/favorites/{product_id}` | Видалити товар зі свого обраного. |
| GET, POST | `/orders` | Переглянути замовлення або оформити замовлення з кошика. |
| GET | `/delivery/cities`, `/delivery/branches` | Знайти місто або відділення Нової пошти під час оформлення. |
| GET, POST, DELETE | `/products/{id}/stock-alert` | Перевірити, створити або скасувати свою підписку на наявність товару в Discord. |
| GET | `/orders/{id}` | Переглянути замовлення як власник, менеджер або адміністратор. |
| PATCH | `/orders/{id}/status` | Змінити статус як менеджер або адміністратор чи скасувати своє замовлення до відправлення. |
| POST | `/discord/link-code` | Створити код прив’язки Discord. |
| GET, DELETE | `/discord/link` | Перевірити або видалити прив’язку. |

Для каталогу доступні `category`, `animal`, `brand`, `min_price`, `max_price`, `in_stock` і `search`. Параметри `ordering`, `page` і `page_size` керують сортуванням та пагінацією. За замовчуванням API повертає 24 товари на сторінку. Адміністратор може фільтрувати список замовлень за `status`.

Пошук Нової пошти відбувається на сервері. Для міст передавай `q` і, за потреби, `page`. Довідник повертає назви, області й підписане значення `selection`, яке під час оформлення передається як `city_selection`. Місто можна вибрати зі списку вже після першої літери. Для пошуку пунктів видачі передавай ідентифікатор міста `city` і, за потреби, `q` та `kind=branch` або `kind=locker`. Після вибору міста для поштомата автоматично відкривається карта OpenStreetMap. Вона завантажує поштомати сторінками через `/delivery/lockers` і додає позначки у видимій частині карти. Власний ключ API можна задати через `NOVA_POSHTA_API_KEY` у `.env`. [Документація API Нової пошти](https://devcenter.novaposhta.ua/) · [OpenStreetMap](https://www.openstreetmap.org/copyright)

Приклад публічного запиту, який дістає до п’яти доступних товарів Royal Canin у порядку зростання ціни.

```powershell
Invoke-RestMethod 'http://127.0.0.1:8000/api/products?brand=Royal%20Canin&in_stock=true&ordering=price&page_size=5'
```

## Безпека

- Секрети (`SECRET_KEY`, токени Discord, ключі R2 і Нової пошти) читаються лише з `.env`, який не потрапляє в Git.
- Паролі перевіряються валідаторами Django, після зміни пароля раніше видані JWT відкликаються.
- Вхід і реєстрація обмежені 10 спробами на хвилину з однієї IP-адреси.
- Права перевіряються на бекенді для кожного запиту, а не лише приховуванням кнопок на вітрині.
- Для розгортання за HTTPS вистачає `LYJESS_DEBUG=False` і `USE_HTTPS=True`: вмикаються редирект на HTTPS, HSTS і захищені cookie. Перевірка:

```powershell
$env:LYJESS_DEBUG='False'; $env:USE_HTTPS='True'; .\.venv\Scripts\python.exe manage.py check --deploy
```

## Тести

Автоматизовані сценарії охоплюють API, бізнес-логіку та роботу вітрини в Chromium. Серед них — права покупця, менеджера й адміністратора, відкликання токенів після зміни пароля, перевірка залишків і точності сум, відкат невдалого оформлення, доставка, фільтри, сповіщення про наявність, повний шлях від реєстрації до скасування замовлення та відновлення профілю після тимчасового збою.

```powershell
.\.venv\Scripts\python.exe -m flake8 .
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe -m pytest -m "not browser"
```

Браузерні тести використовують Playwright і локальні тестові сервери. Під’єднувати реальний Discord чи R2 для них не потрібно.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-browser.txt
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe -m pytest -m browser
```

[GitHub Actions](.github/workflows/ci.yml) запускає лінтер, перевірку міграцій, бекенд-тести зі звітом покриття та браузерні тести для pull request і push у `main`.

## Команда

[Борис](https://github.com/nklefdd) і [Богдан](https://github.com/k0bz3v666).

| Учасник | Бекенд | Тести |
| --- | --- | --- |
| Борис | Каркас проєкту, єдиний формат помилок, ролі й permissions, реєстрація та JWT, вхід за телефоном, зміна пароля, каталог, бренди й імпорт, Discord (прив'язка, бот, сповіщення про статус і наявність), довідник Нової пошти, фото в R2 | `test_catalog`, `test_change_password`, `test_discord`, `test_order_discord`, `test_stock_alerts`, `test_delivery_directory`, `test_health`, частина `test_auth`, браузерні тести |
| Богдан | Кошик, обране, оформлення замовлення з блокуванням залишків, переходи й скасування статусів, CI | `test_cart`, `test_favorites`, `test_users`, базові сценарії `test_orders`, частина `test_auth` |

Для спільної роботи створюємо гілки від актуального `main` і перевіряємо зміни через pull request, CI та рев’ю. Локальні секрети, SQLite-базу й завантажені фото тримаємо поза Git.
