# Ly-Jess

Навчальний вебпроєкт зоомагазину в селі Чайки. Онлайн-каталог містить корми, ласощі, амуніцію й аксесуари. Тварин можна придбати безпосередньо в магазині.

Команда: [Борис](https://github.com/nklefdd) і [Богдан](https://github.com/k0bz3v666).

## Поточні можливості

- Реєстрація, вхід за телефоном, профіль, зміна пароля й авторизація через JWT.
- Каталог із пошуком, фільтрами, сортуванням і пагінацією. Товари й категорії редагує адміністратор.
- Прив’язка акаунта Ly-Jess до Discord за одноразовим кодом.
- Двомовний сайт із каталогом, сторінками товарів, кошиком, обраним і профілем користувача.
- Оформлення замовлень із самовивозом або доставкою Новою поштою. Адміністратор змінює статус у Django Admin або через API.
- Прив’язані користувачі отримують Discord-сповіщення про зміну статусу.

Стек: Django 5.2, Django REST Framework, Simple JWT, SQLite, discord.py, HTML, CSS та JavaScript.

## Локальний запуск у Windows

У корені репозиторію відкрий PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```

Скопіюй згенероване значення в `SECRET_KEY` у локальному `.env`. Для локального запуску достатньо налаштувань із `.env.example`. Якщо PowerShell успадкував інше значення `DEBUG`, у цьому терміналі можна встановити `$env:DEBUG = 'True'`.

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_products
.\.venv\Scripts\python.exe manage.py runserver
```

API працює за адресою `http://127.0.0.1:8000/api`. Команда `seed_products` додає 6 категорій і 780 демонстраційних товарів. Повторний запуск оновлює ці записи за SKU.

У другому терміналі, також із кореня репозиторію, запусти фронтенд:

```powershell
.\.venv\Scripts\python.exe -m http.server 5500 --bind 127.0.0.1 --directory frontend
```

Відкрий `http://127.0.0.1:5500/index.html`. Якщо каталог повертає помилку `no such table`, перевір, що `migrate` виконано саме в копії репозиторію, з якої запущено Django. Кожна копія має свою SQLite-базу.

## Фото товарів (Cloudflare R2)

Фото товарів не зберігаються в Git. Вони лежать у публічному бакеті Cloudflare R2, а API віддає повні посилання на них, якщо в `.env` задано `IMAGE_BASE_URL`:

```
IMAGE_BASE_URL=https://pub-xxxx.r2.dev
```

Якщо змінна порожня, API повертає відносні шляхи `img/products/...`, і фото беруться з локальної папки `frontend/img/products/`.

Заливка фото в бакет (потрібні ключі `R2_*` у `.env`):

```powershell
.\.venv\Scripts\python.exe -m pip install boto3
.\.venv\Scripts\python.exe tools/upload_images.py --dry-run
.\.venv\Scripts\python.exe tools/upload_images.py
```

Скрипт пропускає файли, які вже є в бакеті, тому його можна запускати повторно.

## Discord-бот

Задай `DISCORD_BOT_TOKEN` і `DISCORD_INVITE_URL` у локальному `.env` та запусти бота в окремому терміналі:

```powershell
.\.venv\Scripts\python.exe manage.py run_discord_bot
```

Користувач отримує код прив’язки в профілі. У Discord команда `/link` прив’язує акаунт, `/me` показує стан прив’язки, а `/unlink` відв’язує акаунт. Код діє 10 хвилин і використовується один раз.

## REST API

Усі шляхи починаються з `/api` і не мають кінцевого слеша. Для захищених запитів передавай `Authorization: Bearer <access_token>`.

| Метод | Шлях | Призначення |
| --- | --- | --- |
| GET | `/health` | Стан API |
| POST | `/auth/register` | Реєстрація з іменем, телефоном і паролем |
| POST | `/auth/login` | Вхід за телефоном і паролем. Підтримуються також username та email |
| POST | `/auth/refresh`, `/auth/logout` | Оновити access-токен або відкликати refresh-токен |
| GET, PATCH | `/auth/me` | Переглянути або оновити профіль |
| POST | `/auth/change-password` | Змінити поточний пароль |
| GET | `/users` | Список користувачів для адміністратора |
| GET, PATCH | `/users/{id}` | Переглянути або оновити користувача як адміністратор |
| GET | `/categories` | Категорії з кількістю активних товарів |
| GET | `/products`, `/products/{id}` | Каталог і картка товару |
| POST | `/categories`, `/products` | Створити запис як адміністратор |
| PUT, PATCH, DELETE | `/categories/{id}`, `/products/{id}` | Змінити або видалити запис як адміністратор |
| POST | `/discord/link-code` | Створити код прив’язки |
| GET, DELETE | `/discord/link` | Перевірити або видалити прив’язку |
| GET, DELETE | `/cart` | Переглянути або очистити свій кошик |
| POST | `/cart/items` | Додати товар або збільшити кількість |
| PATCH, DELETE | `/cart/items/{id}` | Змінити кількість або видалити позицію свого кошика |
| GET, POST | `/favorites` | Переглянути обране або додати товар |
| DELETE | `/favorites/{product_id}` | Видалити товар зі свого обраного |
| GET, POST | `/orders` | Переглянути замовлення або оформити замовлення з кошика |
| GET | `/orders/{id}` | Переглянути замовлення як власник або адміністратор |
| PATCH | `/orders/{id}/status` | Змінити статус як адміністратор або скасувати своє замовлення до відправлення |

Фільтри каталогу: `category`, `animal`, `brand`, `min_price`, `max_price`, `in_stock` і `search`. Параметри `ordering`, `page` та `page_size` керують сортуванням і пагінацією. За замовчуванням API повертає 24 товари на сторінку.

Адміністратор бачить усі замовлення й може фільтрувати їх через `?status=`. Оформлення фіксує ціни, списує товари й очищує кошик в одній транзакції. Скасування дозволене до відправлення та повертає залишки на склад.

## Перевірки перед PR

```powershell
.\.venv\Scripts\python.exe -m flake8 .
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe -m pytest
```

Нові гілки створюємо від оновленого `main`. Перед мерджем потрібні успішний CI і рев’ю напарника. `.env`, локальну SQLite-базу та завантажені фото товарів у Git не додаємо.
