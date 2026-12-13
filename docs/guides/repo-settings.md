# تنظیمات مخزن

این راهنما فقط برای کادر درس است. همه تنظیمات با حساب مالک مخزن و از بخش Settings انجام می‌شوند و یک بار کافی است.

## ۱. General

| بخش | تنظیم |
| --- | --- |
| Features | Issues روشن؛ Wiki، Projects و Discussions خاموش |
| Pull Requests | فقط Allow squash merging روشن، با پیام پیش‌فرض Pull request title and description؛ Allow merge commits و Allow rebase merging خاموش |
| Pull Requests | Automatically delete head branches روشن |

## ۲. Rules › Rulesets › New branch ruleset

| تنظیم | مقدار |
| --- | --- |
| Ruleset name | `main` |
| Enforcement status | Active |
| Bypass list | Repository admin (فقط برای اضطرار) |
| Target branches | Include default branch |
| Restrict deletions | روشن |
| Require linear history | روشن |
| Require a pull request before merging | روشن: Required approvals = 1، Dismiss stale pull request approvals when new commits are pushed، Require review from Code Owners، Require conversation resolution before merging؛ Allowed merge methods = Squash |
| Require status checks to pass | روشن: بررسی `ci-ok`؛ گزینه Require branches to be up to date before merging خاموش |
| Block force pushes | روشن |

بررسی `ci-ok` پس از نخستین اجرای CI در فهرست بررسی‌ها دیده می‌شود.

## ۳. Code security

Secret scanning و Push protection را روشن کنید. Dependabot alerts و Dependabot security updates هم روشن باشند.

## ۴. Actions › General

در بخش Workflow permissions گزینه Read repository contents and packages permissions را انتخاب کنید و Allow GitHub Actions to create and approve pull requests را خاموش نگه دارید. هر گردش‌کار دسترسی لازم خود را در فایل خودش تعیین می‌کند.

## ۵. اعضا و تیم‌ها

۱. نام کاربری GitHub اعضای هر تیم را در `members` همان تیم در [`catalog/services.yaml`](../../catalog/services.yaml) بنویسید، `python scripts/se.py generate` را اجرا کنید و نتیجه را با یک PR ادغام کنید.

۲. در Settings › Collaborators هر عضو را با نقش Write و هر مربی را با نقش Triage دعوت کنید. CODEOWNERS فقط کسانی را می‌شناسد که دسترسی نوشتن دارند.

## ۶. برچسب‌ها

پس از ادغام نخستین PR، در Actions گردش‌کار Sync labels را یک بار با Run workflow اجرا کنید. این گردش‌کار برچسب‌های فایل `.github/labels.yml` را می‌سازد و با هر تغییر آن فایل خودکار دوباره اجرا می‌شود. برچسب‌های پیش‌فرض GitHub مانند `bug` و `enhancement` را می‌توانید دستی حذف کنید.

## ۷. انتقال به سازمان GitHub

اگر مخزن به یک Organization منتقل شود، تنظیمات بالا و تاریخچه می‌مانند. پس از انتقال می‌توان برای هر تیم یک تیم GitHub ساخت و CODEOWNERS را به‌جای نام کاربری‌ها با نام تیم‌ها ساخت.
