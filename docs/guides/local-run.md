# اجرای محلی

همه دستورها از ریشه مخزن و با ابزار `scripts/se.py` اجرا می‌شوند که روی Linux، macOS و Windows یکسان کار می‌کند.

## پیش‌نیازها

| ابزار | کاربرد |
| --- | --- |
| Python 3.12 یا تازه‌تر | ابزار مخزن و سرویس‌های Django |
| Git | کار با مخزن |
| Docker با Compose نسخه ۲ (مانند Docker Desktop) | اجرای سرویس‌ها، پایگاه داده آن‌ها و mock قراردادها |

بسته‌های ابزار مخزن را یک بار نصب کنید:

```bash
pip install -r scripts/requirements.txt
```

## دستورها

| دستور | کار |
| --- | --- |
| `python scripts/se.py check` | همان بررسی‌هایی که CI روی هر PR اجرا می‌کند: کاتالوگ، فایل‌های ساخته‌شده، ساختار `srs.md`، پیوندهای اسناد و فایل‌های ممنوع |
| `python scripts/se.py up` | ساخت و اجرای همه سرویس‌هایی که کد دارند |
| `python scripts/se.py up s4` | ساخت و اجرای یک سرویس و پایگاه داده آن |
| `python scripts/se.py down` | توقف همه کانتینرهایی که `up` اجرا کرده است |
| `python scripts/se.py mock c1` | اجرای mock یک قرارداد منتشرشده روی پورت همان سرویس |
| `python scripts/se.py fix s4` | مرتب کردن قالب کد Python سرویس پیش از PR |

پس از `up s4`، سرویس روی پورت خودش در دسترس است، مانند `http://localhost:9104/health/`. پورت هر تیم در [جدول سرویس‌ها](../../README.md) آمده است.

## اجرای یک سرویس Django بدون Docker

برای توسعه سریع، می‌توانید سرویس را بدون Docker و با پایگاه داده SQLite محلی اجرا کنید:

```bash
cd services/s4
python -m venv .venv
source .venv/bin/activate        # در Windows: .venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
python src/manage.py migrate
python src/manage.py runserver 9104
pytest                            # آزمون‌های سرویس
```

تنظیمات محلی را در فایل `.env` بنویسید که از روی `.env.example` ساخته می‌شود. فایل `.env` هرگز کامیت نمی‌شود.
