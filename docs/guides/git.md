# Git و GitHub در این مخزن

این راهنما فقط همان بخشی از Git را می‌گوید که برای کار در این مخزن لازم است. روند کامل کار و قاعده‌های بازبینی در [CONTRIBUTING.md](../../CONTRIBUTING.md) آمده است.

## یک بار برای همیشه

۱. Git را نصب کنید و نام و رایانامه کامیت‌ها را تنظیم کنید. برای اینکه رایانامه شخصی شما در تاریخچه عمومی مخزن نیاید، می‌توانید از رایانامه noreply خود GitHub استفاده کنید؛ این نشانی در GitHub، بخش Settings و سپس Emails دیده می‌شود.

```bash
git config --global user.name "Your Name"
git config --global user.email "12345678+username@users.noreply.github.com"
```

۲. دعوت‌نامه مخزن را بپذیرید و مخزن را clone کنید. برای ورود به GitHub از خط فرمان، برای نمونه Git Credential Manager (همراه Git برای Windows) یا دستور `gh auth login` کافی است.

```bash
git clone https://github.com/MajidNami/Software-Engineering-1405-01_G1.git
```

## چرخه هر کار

```bash
git switch main
git pull                                   # آخرین نسخه main
git switch -c s4/docs/srs-p3               # شاخه تازه برای همین کار
git add services/s4/docs/srs.md
git commit -m "تبدیل سند فاز ۳ به Markdown"
git push -u origin s4/docs/srs-p3          # سپس در GitHub روی Compare & pull request بزنید
```

هر شاخه برای یک کار کوچک است. کار را در چند کامیت کوچک انجام دهید و زود PR باز کنید؛ PR کوچک زودتر بازبینی و ادغام می‌شود. پس از ادغام، به `main` برگردید، `git pull` کنید و برای کار تازه شاخه تازه بسازید.

اگر بازبین تغییری خواست، روی همان شاخه کامیت تازه بسازید و `git push` کنید؛ PR خودکار به‌روز می‌شود.

## مشکلات رایج

| مشکل | راه حل |
| --- | --- |
| push به `main` رد شد | تغییر مستقیم `main` ممکن نیست. با `git switch -c <شاخه>` شاخه بسازید؛ تغییرهای کامیت‌نشده با شما می‌آیند |
| GitHub می‌گوید شاخه با `main` تداخل ‎(conflict)‎ دارد | `git pull origin main`، تداخل را در فایل‌های نشان‌داده‌شده حل کنید، سپس `git add`، `git commit` و `git push` |
| فایل `.env` یا رمزی را کامیت کرده‌اید | [SECURITY.md](../../SECURITY.md) را دنبال کنید؛ ابتدا رمز را باطل کنید |
| بررسی `ci-ok` قرمز است | روی Details بزنید؛ پیام هر بررسی دستور درست کردن را می‌گوید. پیش از push می‌توانید `python scripts/se.py check` را اجرا کنید |
| PR تأیید لازم دارد | از یک هم‌تیمی بخواهید در بخش Reviewers بازبینی کند؛ نویسنده PR نمی‌تواند PR خودش را تأیید کند |
