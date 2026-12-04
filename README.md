# Інтернет-магазин зоотоварів 'Ly-Jess'

## Команда

- [Борис](https://github.com/nklefdd) — акаунти, каталог, інтеграції Discord і Нової пошти, тести цих фіч.
- [Богдан](https://github.com/k0bz3v666) — кошик, обране, замовлення, тести цих фіч.

## Опис

«Ly-Jess» — інтернет-магазин зоотоварів у Чайках. Бекенд працює на Django REST Framework і SQLite, вхід використовує JWT.

## Ролі

- Гість (переглядає каталог).
- Покупець (керує кошиком, обраним і власними замовленнями).
- Менеджер (керує товарами, залишками й замовленнями).
- Адміністратор (керує магазином, користувачами й ролями).

## Основний функціонал

На сайті можна шукати товари, фільтрувати за категорією, брендом, ціною та наявністю, додавати їх у кошик і обране. Покупець оформлює самовивіз або доставку Новою поштою з оплатою при отриманні. Статус можна переглянути в профілі, а замовлення скасувати до відправлення.

## Особливість проєкту

- Під час оформлення сервер фіксує ціну, списує залишки й очищає кошик в одній транзакції. Скасування повертає товар на склад.
- Довідник Нової пошти допомагає вибрати відділення або поштомат. Discord-бот повідомляє про зміну статусу замовлення й повернення товару в наявність. Discord обрали після запровадження комерційних умов для нових ботів Viber.
- Пряме підключення до SkyService реалізувати не вдалося. Частину товарних даних вивантажили як таблиці й перетворили на [JSON](data/products.json) без генерації товарів через ШІ. Скрипти [знаходять фото](tools/fetch_images.py) та [завантажують їх у Cloudflare R2](tools/upload_images.py). Локальна копія сайту показує ті самі фото з публічної адреси сховища.

## Запуск

Бекенд у PowerShell із Python 3.12.

```powershell
py -3.12 -m venv .venv
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install -r requirements.txt
if (-not (Test-Path -LiteralPath .env)) {
    $secret = & $python -c "import secrets; print(secrets.token_urlsafe(48))"
    (Get-Content -LiteralPath .env.example -Raw).Replace('SECRET_KEY=', "SECRET_KEY=$secret").Replace(
        'IMAGE_BASE_URL=', 'IMAGE_BASE_URL=https://pub-10a913bb0fc54130902bbc52ed2459ae.r2.dev'
    ) | Set-Content -LiteralPath .env -Encoding ascii
}
& $python manage.py migrate
& $python manage.py seed_products
& $python manage.py seed_demo
& $python manage.py runserver 127.0.0.1:8000
```

- [Вітрина](http://127.0.0.1:5500/)
- [Swagger API](http://127.0.0.1:8000/api/docs)
- [Django Admin](http://127.0.0.1:8000/admin/)

Фронтенд в окремому терміналі.

```powershell
.\.venv\Scripts\python.exe -m http.server 5500 --bind 127.0.0.1 --directory frontend
```

Демо-покупець входить за телефоном `+380500000102`, менеджер — `+380500000101`, а для Django Admin використовується `demo_admin`. Пароль демо-акаунтів — `LyJess-Demo-2026`. Для Discord заповни `DISCORD_BOT_TOKEN` і `DISCORD_INVITE_URL` у `.env` та запусти `.\.venv\Scripts\python.exe manage.py run_discord_bot`.

Тести бекенду — `.\.venv\Scripts\python.exe -m pytest -m "not browser"`.
