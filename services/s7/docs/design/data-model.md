# طراحی داده — S7 Heritage & History

## تصمیم‌های اصلی

- **استفاده از PostGIS:** بله؛ از افزونه `PostGIS` در PostgreSQL استفاده می‌شود. برای نگهداری محدوده و حریم آثار تاریخی و نام‌های تاریخی از `GEOMETRY(GEOMETRY, 4326)` استفاده می‌شود تا علاوه بر شکل اصلی یعنی چندضلعی (`Polygon`)، در صورت نبود مرز چندضلعی (مانند برخی رکوردهای اولیه یا موقعیت‌های تقریبی محوطه‌های حساس) نگهداری نقطه (`Point`) نیز ممکن باشد؛ برای عناصر میراث ناملموس این ستون تهی (`NULL`) می‌ماند. برای محل عکس‌های قدیمی از `GEOMETRY(POINT, 4326)` استفاده می‌شود و همه ستون‌های مکانی برای پاسخ به پرس‌وجوی «یافتن آثار تاریخی در فاصله مشخص از یک مسیر» (`US-05` / `FR-05.1` برای سرویس `S6`) با شاخص `GiST` نمایه‌سازی می‌شوند.
- **نحوه نگهداری داده سرویس‌های دیگر:** داده‌هایی که مالکیت آن‌ها با سرویس‌های دیگر است (مانند شناسه مکان از `C1`، نشانی مقاله روایی از `C2`، فایل‌های رسانه از `S5` و روایت‌های مرتبط از `S8`) در پایگاه داده `S7` کپی یا بازآفرینی نمی‌شوند. در جدول‌های `S7` فقط شناسه مرجع آن‌ها (`place_id`، `user_id`، `media_id`، `encyclopedia_article_id`) بدون تعریف کلید خارجی ذخیره می‌شود و اطلاعات نمایشی آن‌ها در لحظه درخواست از سرویس مالک خوانده می‌شود. تنها داده‌ای که از `S5` برای چرخه بازبینی و ثبت تاریخچه وضعیت اثر دریافت می‌شود، شناسه گزارش آسیب (`external_damage_report_id`) است.
- **نسخه‌بندی و کنترل دسترسی:** شناسنامه آثار دارای جدول تاریخچه نسخه (`s7_heritage_site_version`) است تا آخرین نسخه تأییدشده از اصلاحیه‌های موقت جدا بماند. همچنین فیلد `is_sensitive` در جدول اصلی اثر مشخص می‌کند که آیا مختصات دقیق (`geom`) فقط برای نقش پژوهشگر مجاز نمایش داده شود یا باید موقعیت تقریبی (`approximate_geom`) برگردانده شود.
- **پشتیبان‌گیری:** پشتیبان‌گیری خودکار روزانه با `pg_dump` (همراه با خروجی `PostGIS` در قالب باینری/فشرده) در محیط عملیاتی انجام می‌شود و نسخه‌های پشتیبان به مدت ۳۰ روز در فضای ذخیره‌سازی جداگانه نگهداری می‌شوند. برای تغییرات حساس ساختار جدول‌ها از migrationهای نسخه‌بندی‌شده Django استفاده می‌شود.

---

## نمودار ER

نمودار زیر ساختار پایگاه داده سرویس `S7` را تا سطح نرمال سوم (`3NF`) نشان می‌دهد. هیچ کلید خارجی‌ای به جدول‌های سرویس‌های دیگر تعریف نشده است.

```mermaid
erDiagram
    s7_period ||--o{ s7_heritage_site : "has construction period"
    s7_period ||--o{ s7_historical_name : "belongs to period"
    s7_heritage_site ||--o{ s7_heritage_site_version : "has versions"
    s7_heritage_site ||--o{ s7_edit_suggestion : "receives suggestions"
    s7_heritage_site ||--o{ s7_historical_name : "may link to"
    s7_heritage_site ||--o{ s7_archive_item : "documented by"
    s7_heritage_site ||--o{ s7_damage_report_ref : "updated from"
    s7_archive_item ||--o{ s7_georeference : "georeferenced by"
    s7_archive_item ||--o{ s7_document_transcription : "transcribed by"
    s7_archive_item ||--o{ s7_photo_location_vote : "located by"
    s7_georeference ||--o{ s7_georeference_gcp : "uses control points"

    s7_period {
        bigint id PK
        varchar code UK "NOT NULL"
        varchar title "NOT NULL"
        varchar start_edtf "NOT NULL"
        varchar end_edtf
        text description
        timestamptz created_at "NOT NULL"
    }

    s7_heritage_site {
        bigint id PK
        varchar slug UK "NOT NULL"
        varchar title "NOT NULL"
        varchar site_type "NOT NULL (building, site, fabric, intangible)"
        varchar national_reg_no
        bigint period_id FK "NULLABLE"
        bigint place_id "NULLABLE, place in C1"
        varchar encyclopedia_article_id "NULLABLE, article in C2"
        varchar current_status "NOT NULL (open, closed_restoration, closed_damage)"
        text visiting_hours
        text visiting_conditions
        boolean is_sensitive "NOT NULL"
        geometry geom "Polygon/Point 4326, NULLABLE"
        geometry approximate_geom "Polygon/Point 4326, NULLABLE"
        text source_reference "NOT NULL"
        int current_version "NOT NULL"
        timestamptz created_at "NOT NULL"
        timestamptz updated_at "NOT NULL"
    }

    s7_heritage_site_version {
        bigint id PK
        bigint site_id FK "NOT NULL"
        int version_number "NOT NULL"
        jsonb snapshot "NOT NULL"
        bigint approved_by_user_id "NOT NULL, user in core"
        text change_summary
        timestamptz published_at "NOT NULL"
    }

    s7_edit_suggestion {
        bigint id PK
        bigint site_id FK "NOT NULL"
        bigint submitted_by_user_id "NOT NULL, user in core"
        varchar target_field "NOT NULL"
        text proposed_value "NOT NULL"
        text source_reference "NOT NULL"
        varchar status "NOT NULL (pending_review, published, rejected)"
        text rejection_reason
        bigint reviewed_by_user_id "NULLABLE, user in core"
        timestamptz created_at "NOT NULL"
        timestamptz reviewed_at
    }

    s7_historical_name {
        bigint id PK
        varchar name "NOT NULL"
        varchar language "NOT NULL"
        bigint period_id FK "NOT NULL"
        bigint place_id "NULLABLE, place in C1"
        bigint site_id FK "NULLABLE"
        varchar date_edtf
        varchar certainty "NOT NULL (certain, probable)"
        text source_reference "NOT NULL"
        geometry area_geom "Polygon/Point 4326, NULLABLE"
        timestamptz created_at "NOT NULL"
    }

    s7_archive_item {
        bigint id PK
        bigint site_id FK "NULLABLE"
        varchar media_id "NOT NULL, media in S5"
        varchar item_type "NOT NULL (document, photo, newspaper, map)"
        varchar title "NOT NULL"
        varchar date_edtf "NOT NULL"
        text source_reference "NOT NULL"
        varchar rights_status "NOT NULL"
        varchar status "NOT NULL (pending_review, published, rejected)"
        text rejection_reason
        bigint submitted_by_user_id "NOT NULL, user in core"
        bigint reviewed_by_user_id "NULLABLE, user in core"
        timestamptz created_at "NOT NULL"
        timestamptz reviewed_at
    }

    s7_georeference {
        bigint id PK
        bigint archive_item_id FK "NOT NULL"
        double rmse_meters "NOT NULL"
        varchar transform_library "NOT NULL"
        jsonb transform_params "NOT NULL"
        varchar status "NOT NULL (pending_review, published, rejected)"
        text rejection_reason
        bigint submitted_by_user_id "NOT NULL, user in core"
        bigint reviewed_by_user_id "NULLABLE, user in core"
        timestamptz created_at "NOT NULL"
        timestamptz reviewed_at
    }

    s7_georeference_gcp {
        bigint id PK
        bigint georeference_id FK "NOT NULL"
        double image_x "NOT NULL"
        double image_y "NOT NULL"
        double world_lon "NOT NULL"
        double world_lat "NOT NULL"
    }

    s7_document_transcription {
        bigint id PK
        bigint archive_item_id FK "NOT NULL"
        text content "NOT NULL"
        varchar status "NOT NULL (pending_review, published, rejected)"
        text rejection_reason
        bigint submitted_by_user_id "NOT NULL, user in core"
        bigint reviewed_by_user_id "NULLABLE, user in core"
        timestamptz created_at "NOT NULL"
        timestamptz reviewed_at
    }

    s7_photo_location_vote {
        bigint id PK
        bigint archive_item_id FK "NOT NULL"
        bigint submitted_by_user_id "NOT NULL, user in core"
        geometry point_geom "Point 4326, NOT NULL"
        double heading_degrees
        varchar status "NOT NULL (pending_review, published, rejected)"
        timestamptz created_at "NOT NULL"
    }

    s7_damage_report_ref {
        bigint id PK
        bigint site_id FK "NOT NULL"
        varchar external_damage_report_id UK "NOT NULL, report in S5"
        varchar new_site_status "NOT NULL"
        varchar status "NOT NULL (pending_review, published, rejected)"
        text rejection_reason
        bigint reviewed_by_user_id "NULLABLE, user in core"
        boolean sent_to_s4 "NOT NULL"
        timestamptz received_at "NOT NULL"
        timestamptz reviewed_at
    }
```

---

## توضیح جدول‌ها

### `s7_period`
فهرست دوره‌های تاریخی (مانند صفوی، قاجار و پهلوی) با بازه زمانی در قالب استاندارد `EDTF`.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | `BIGINT` | کلید اصلی | شناسه دوره |
| `code` | `VARCHAR(50)` | یکتا، غیرخالی | کد کوتاه انگلیسی دوره |
| `title` | `VARCHAR(100)` | غیرخالی | نام فارسی دوره تاریخی |
| `start_edtf` | `VARCHAR(32)` | غیرخالی | تاریخ شروع در قالب `EDTF` |
| `end_edtf` | `VARCHAR(32)` | تهی‌پذیر | تاریخ پایان در قالب `EDTF` |
| `description` | `TEXT` | تهی‌پذیر | توضیح کوتاه دوره |
| `created_at` | `TIMESTAMPTZ` | غیرخالی | زمان ثبت |

| `id` | `code` | `title` | `start_edtf` | `end_edtf` | `description` | `created_at` |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `safavid` | صفوی | `1501` | `1736` | دوره حکومت صفویان در ایران | `2026-12-28T10:00:00+03:30` |
| 2 | `qajar` | قاجار | `1789` | `1925` | دوره حکومت قاجاریان در ایران | `2026-12-28T10:00:00+03:30` |
| 3 | `naseri` | ناصری (قاجار) | `1848` | `1896` | عصر ناصرالدین‌شاه قاجار | `2026-12-28T10:00:00+03:30` |

### `s7_heritage_site`
شناسنامه اصلی آثار تاریخی (بنا، محوطه، بافت تاریخی و میراث ناملموس) شامل وضعیت فعلی، ساعت بازدید و محدوده مکانی.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | `BIGINT` | کلید اصلی | شناسه یکتای اثر |
| `slug` | `VARCHAR(120)` | یکتا، غیرخالی | شناسه خوانا برای آدرس‌دهی |
| `title` | `VARCHAR(200)` | غیرخالی | عنوان اثر تاریخی |
| `site_type` | `VARCHAR(32)` | غیرخالی، `CHECK` | یکی از: `building`، `site`، `fabric`، `intangible` |
| `national_reg_no` | `VARCHAR(64)` | تهی‌پذیر | شماره ثبت ملی (در صورت وجود) |
| `period_id` | `BIGINT` | کلید خارجی به `s7_period` | دوره ساخت/انتساب |
| `place_id` | `BIGINT` | تهی‌پذیر | شناسه مکان در `C1` (بدون کلید خارجی) |
| `encyclopedia_article_id` | `VARCHAR(100)` | تهی‌پذیر | شناسه مقاله مرتبط در `C2` |
| `current_status` | `VARCHAR(32)` | غیرخالی، پیش‌فرض `open` | یکی از: `open`، `closed_restoration`، `closed_damage` |
| `visiting_hours` | `TEXT` | تهی‌پذیر | ساعت و روزهای کاری اثر (برای `S2`) |
| `visiting_conditions` | `TEXT` | تهی‌پذیر | شرایط بازدید اثر (برای `S2`) |
| `is_sensitive` | `BOOLEAN` | غیرخالی، پیش‌فرض `false` | نشانگر محوطه باستانی آسیب‌پذیر |
| `geom` | `GEOMETRY(GEOMETRY, 4326)` | تهی‌پذیر، شاخص `GiST` | محدوده و حریم دقیق اثر (`Polygon` یا `Point`) |
| `approximate_geom` | `GEOMETRY(GEOMETRY, 4326)` | تهی‌پذیر، شاخص `GiST` | موقعیت تقریبی برای کاربران غیرمجاز (`Polygon` یا `Point`) |
| `source_reference` | `TEXT` | غیرخالی | منبع اصلی اطلاعات شناسنامه |
| `current_version` | `INTEGER` | غیرخالی، پیش‌فرض `1` | شماره آخرین نسخه تأییدشده |
| `created_at` | `TIMESTAMPTZ` | غیرخالی | زمان ایجاد |
| `updated_at` | `TIMESTAMPTZ` | غیرخالی | زمان آخرین به‌روزرسانی |

| `id` | `slug` | `title` | `site_type` | `period_id` | `place_id` | `encyclopedia_article_id` | `current_status` | `is_sensitive` | `current_version` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 10 | `tabatabaei-house-kashan` | خانه طباطبایی‌های کاشان | `building` | 2 | 3045 | `c2-art-104` | `open` | `false` | 2 |
| 11 | `kashan-golabgiri` | آیین گلاب‌گیری کاشان | `intangible` | 1 | 3040 | `c2-art-218` | `open` | `false` | 1 |
| 12 | `sensitive-mound-sample` | محوطه باستانی نمونه | `site` | NULL | NULL | NULL | `open` | `true` | 1 |

### `s7_heritage_site_version`
تاریخچه نسخه‌های تأییدشده شناسنامه هر اثر برای ردیابی تغییرات.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | `BIGINT` | کلید اصلی | شناسه رکورد نسخه |
| `site_id` | `BIGINT` | کلید خارجی به `s7_heritage_site` | اثر مربوط |
| `version_number` | `INTEGER` | غیرخالی، یکتا همراه با `site_id` | شماره نسخه |
| `snapshot` | `JSONB` | غیرخالی | تصویر کامل داده‌های شناسنامه در این نسخه |
| `approved_by_user_id` | `BIGINT` | غیرخالی | شناسه بازبین در هسته سامانه |
| `change_summary` | `TEXT` | تهی‌پذیر | خلاصه تغییر |
| `published_at` | `TIMESTAMPTZ` | غیرخالی | زمان انتشار نسخه |

| `id` | `site_id` | `version_number` | `approved_by_user_id` | `change_summary` | `published_at` |
| --- | --- | --- | --- | --- | --- |
| 1 | 10 | 1 | 201 | ثبت اولیه شناسنامه خانه طباطبایی‌ها | `2026-12-20T12:00:00+03:30` |
| 2 | 10 | 2 | 201 | اصلاح دوره ساخت بر اساس پیشنهاد کاربر | `2026-12-25T16:30:00+03:30` |

### `s7_edit_suggestion`
پیشنهادهای اصلاح شناسنامه ارسال‌شده توسط کاربران؛ تابع مدل حالت `pending_review`، `published` و `rejected`.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | `BIGINT` | کلید اصلی | شناسه پیشنهاد |
| `site_id` | `BIGINT` | کلید خارجی به `s7_heritage_site` | اثر هدف |
| `submitted_by_user_id` | `BIGINT` | غیرخالی | شناسه کاربر مشارکت‌کننده در هسته |
| `target_field` | `VARCHAR(64)` | غیرخالی | نام فیلد پیشنهادی برای تغییر (ملاک تشخیص تعارض) |
| `proposed_value` | `TEXT` | غیرخالی | مقدار پیشنهادی جدید |
| `source_reference` | `TEXT` | غیرخالی | منبع معتبر تغییر |
| `status` | `VARCHAR(32)` | غیرخالی، پیش‌فرض `pending_review` | یکی از: `pending_review`، `published`، `rejected` |
| `rejection_reason` | `TEXT` | تهی‌پذیر | دلیل رد (الزامی هنگام `rejected`) |
| `reviewed_by_user_id` | `BIGINT` | تهی‌پذیر | شناسه بازبین در هسته |
| `created_at` | `TIMESTAMPTZ` | غیرخالی | زمان ثبت |
| `reviewed_at` | `TIMESTAMPTZ` | تهی‌پذیر | زمان بازبینی |

| `id` | `site_id` | `submitted_by_user_id` | `target_field` | `proposed_value` | `status` | `rejection_reason` |
| --- | --- | --- | --- | --- | --- | --- |
| 101 | 10 | 512 | `visiting_hours` | `09:00-18:00` | `pending_review` | NULL |
| 102 | 10 | 518 | `visiting_hours` | `08:30-17:30` | `pending_review` | NULL |
| 103 | 10 | 520 | `national_reg_no` | `1490` | `rejected` | منبع رسمی ارائه نشده است |

### `s7_historical_name`
فرهنگ نام‌های تاریخی مکان‌ها با زبان، دوره، منبع، میزان قطعیت و پیوند احتمالی به شناسه مکان `C1` یا اثر تاریخی.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | `BIGINT` | کلید اصلی | شناسه نام تاریخی |
| `name` | `VARCHAR(150)` | غیرخالی | صورت نوشتاری نام تاریخی |
| `language` | `VARCHAR(20)` | غیرخالی | کد زبان (مثلاً `fa`، `ar`) |
| `period_id` | `BIGINT` | کلید خارجی به `s7_period` | دوره تاریخی |
| `place_id` | `BIGINT` | تهی‌پذیر | شناسه مکان در `C1` (بدون کلید خارجی) |
| `site_id` | `BIGINT` | تهی‌پذیر، کلید خارجی به `s7_heritage_site` | پیوند اختیاری به یک اثر مشخص |
| `date_edtf` | `VARCHAR(32)` | تهی‌پذیر | تاریخ دقیق یا تقریبی (`EDTF`) |
| `certainty` | `VARCHAR(16)` | غیرخالی، `CHECK` | یکی از: `certain`، `probable` |
| `source_reference` | `TEXT` | غیرخالی | منبع تاریخی |
| `area_geom` | `GEOMETRY(GEOMETRY, 4326)` | تهی‌پذیر، شاخص `GiST` | محدوده جغرافیایی مرتبط (`Polygon` یا `Point`) |
| `created_at` | `TIMESTAMPTZ` | غیرخالی | زمان ثبت |

| `id` | `name` | `language` | `period_id` | `place_id` | `certainty` | `date_edtf` |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | طهران | `fa` | 2 | 1001 | `certain` | `1880~` |
| 2 | دارالخلافه ناصری | `fa` | 3 | 1001 | `certain` | `1890~` |

### `s7_archive_item`
فراداده اقلام گنجینه (اسناد، عکس‌ها، بریده‌روزنامه‌ها و نقشه‌های قدیمی) که فایل رسانه آن‌ها در `S5` نگهداری می‌شود.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | `BIGINT` | کلید اصلی | شناسه قلم گنجینه |
| `site_id` | `BIGINT` | تهی‌پذیر، کلید خارجی به `s7_heritage_site` | اثر مرتبط (در صورت وجود) |
| `media_id` | `VARCHAR(128)` | غیرخالی | شناسه رسانه در `S5` (بدون کلید خارجی) |
| `item_type` | `VARCHAR(32)` | غیرخالی، `CHECK` | یکی از: `document`، `photo`، `newspaper`، `map` |
| `title` | `VARCHAR(200)` | غیرخالی | عنوان قلم آرشیوی |
| `date_edtf` | `VARCHAR(32)` | غیرخالی | تاریخ (`EDTF`) |
| `source_reference` | `TEXT` | غیرخالی | منبع آرشیوی |
| `rights_status` | `VARCHAR(64)` | غیرخالی | وضعیت حق استفاده/مجوز |
| `status` | `VARCHAR(32)` | غیرخالی، پیش‌فرض `pending_review` | یکی از: `pending_review`، `published`، `rejected` |
| `rejection_reason` | `TEXT` | تهی‌پذیر | دلیل رد |
| `submitted_by_user_id` | `BIGINT` | غیرخالی | شناسه کاربر ثبت‌کننده |
| `reviewed_by_user_id` | `BIGINT` | تهی‌پذیر | شناسه بازبین |
| `created_at` | `TIMESTAMPTZ` | غیرخالی | زمان ثبت |
| `reviewed_at` | `TIMESTAMPTZ` | تهی‌پذیر | زمان بازبینی |

| `id` | `site_id` | `media_id` | `item_type` | `title` | `date_edtf` | `rights_status` | `status` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 50 | 10 | `s5-med-8841` | `photo` | حیاط خانه طباطبایی‌ها در دوره قاجار | `1895~` | `public-domain` | `published` |
| 51 | NULL | `s5-med-9012` | `map` | نقشه دارالخلافه تهران | `1891` | `public-domain` | `published` |
| 52 | 10 | `s5-med-9105` | `document` | سند وقف‌نامه خانه طباطبایی‌ها | `1888~` | `public-domain` | `published` |

### `s7_georeference` و `s7_georeference_gcp`
نتیجه زمین‌مرجع‌سازی نقشه‌های قدیمی (`US-07` / `FR-07.1`) و نقاط کنترل مشترک (`GCP`) آن‌ها.

| ستون (`s7_georeference`) | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | `BIGINT` | کلید اصلی | شناسه رکورد زمین‌مرجع‌سازی |
| `archive_item_id` | `BIGINT` | کلید خارجی به `s7_archive_item` | نقشه قدیمی مربوط |
| `rmse_meters` | `DOUBLE PRECISION` | غیرخالی، `CHECK (rmse_meters >= 0 AND rmse_meters <= 20)` | خطای انطباق بر حسب متر (`DE-02`) |
| `transform_library` | `VARCHAR(64)` | غیرخالی | نام کتابخانه آماده تبدیل هندسی |
| `transform_params` | `JSONB` | غیرخالی | پارامترهای تبدیل هندسی |
| `status` | `VARCHAR(32)` | غیرخالی | یکی از: `pending_review`، `published`، `rejected` |
| `rejection_reason` | `TEXT` | تهی‌پذیر | دلیل رد |
| `submitted_by_user_id` | `BIGINT` | غیرخالی | شناسه کاربر ثبت‌کننده |
| `reviewed_by_user_id` | `BIGINT` | تهی‌پذیر | شناسه بازبین |
| `created_at` | `TIMESTAMPTZ` | غیرخالی | زمان ثبت |
| `reviewed_at` | `TIMESTAMPTZ` | تهی‌پذیر | زمان بازبینی |

| `id` | `archive_item_id` | `rmse_meters` | `transform_library` | `transform_params` | `status` | `rejection_reason` | `submitted_by_user_id` | `reviewed_by_user_id` | `created_at` | `reviewed_at` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 51 | `8.4` | `gdal` | `{"method": "affine", "order": 1}` | `published` | NULL | 512 | 201 | `2026-12-22T11:00:00+03:30` | `2026-12-23T09:30:00+03:30` |
| 2 | 51 | `14.2` | `gdal` | `{"method": "affine", "order": 1}` | `rejected` | پراکندگی نقاط کنترل متوازن نیست | 518 | 201 | `2026-12-24T15:10:00+03:30` | `2026-12-25T10:00:00+03:30` |

| ستون (`s7_georeference_gcp`) | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | `BIGINT` | کلید اصلی | شناسه نقطه کنترل |
| `georeference_id` | `BIGINT` | کلید خارجی به `s7_georeference` | رکورد زمین‌مرجع‌سازی والد |
| `image_x` | `DOUBLE PRECISION` | غیرخالی | مختصات X روی تصویر نقشه قدیمی |
| `image_y` | `DOUBLE PRECISION` | غیرخالی | مختصات Y روی تصویر نقشه قدیمی |
| `world_lon` | `DOUBLE PRECISION` | غیرخالی | طول جغرافیایی روی نقشه امروز |
| `world_lat` | `DOUBLE PRECISION` | غیرخالی | عرض جغرافیایی روی نقشه امروز |

| `id` | `georeference_id` | `image_x` | `image_y` | `world_lon` | `world_lat` |
| --- | --- | --- | --- | --- | --- |
| 1 | 1 | `1240.0` | `2150.0` | `51.4205` | `35.6795` |
| 2 | 1 | `3420.5` | `1980.0` | `51.4250` | `35.6860` |
| 3 | 1 | `2105.0` | `4010.5` | `51.4112` | `35.6762` |

*(۳ ردیف بالا نمونه نمایشی بخشی از حداقل ۴ نقطه کنترل رکورد `georeference_id = 1` هستند.)*

### `s7_document_transcription`
متن بازخوانی‌شده اسناد قدیمی توسط کاربران در صف بازبینی.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | `BIGINT` | کلید اصلی | شناسه بازخوانی |
| `archive_item_id` | `BIGINT` | کلید خارجی به `s7_archive_item` | سند مرتبط |
| `content` | `TEXT` | غیرخالی | متن بازخوانی‌شده |
| `status` | `VARCHAR(32)` | غیرخالی | یکی از: `pending_review`، `published`، `rejected` |
| `rejection_reason` | `TEXT` | تهی‌پذیر | دلیل رد |
| `submitted_by_user_id` | `BIGINT` | غیرخالی | شناسه کاربر |
| `reviewed_by_user_id` | `BIGINT` | تهی‌پذیر | شناسه بازبین |
| `created_at` | `TIMESTAMPTZ` | غیرخالی | زمان ثبت |
| `reviewed_at` | `TIMESTAMPTZ` | تهی‌پذیر | زمان بازبینی |

| `id` | `archive_item_id` | `content` | `status` | `rejection_reason` | `submitted_by_user_id` | `reviewed_by_user_id` | `created_at` | `reviewed_at` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 52 | متن نمونه بازخوانی‌شده بند نخست وقف‌نامه خانه طباطبایی‌ها | `published` | NULL | 512 | 201 | `2026-12-23T14:00:00+03:30` | `2026-12-24T09:00:00+03:30` |
| 2 | 52 | نسخه پیشنهادی اصلاح‌شده بند دوم وقف‌نامه | `pending_review` | NULL | 518 | NULL | `2026-12-27T11:20:00+03:30` | NULL |

### `s7_photo_location_vote`
پیشنهادهای مکانی و جهت دید عکس‌های قدیمی که برای خوشه‌بندی و تعیین موقعیت نهایی استفاده می‌شوند.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | `BIGINT` | کلید اصلی | شناسه پیشنهاد مکان عکس |
| `archive_item_id` | `BIGINT` | کلید خارجی به `s7_archive_item` | عکس قدیمی مرتبط |
| `submitted_by_user_id` | `BIGINT` | غیرخالی | شناسه کاربر مشارکت‌کننده |
| `point_geom` | `GEOMETRY(POINT, 4326)` | غیرخالی، شاخص `GiST` | مختصات پیشنهادی محل عکس |
| `heading_degrees` | `DOUBLE PRECISION` | تهی‌پذیر | زاویه دید دوربین (۰ تا ۳۶۰) |
| `status` | `VARCHAR(32)` | غیرخالی | یکی از: `pending_review`، `published`، `rejected` |
| `created_at` | `TIMESTAMPTZ` | غیرخالی | زمان ثبت |

| `id` | `archive_item_id` | `submitted_by_user_id` | `point_geom` | `heading_degrees` | `status` | `created_at` |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 50 | 512 | `SRID=4326;POINT(51.4390 33.9750)` | `185.0` | `published` | `2026-12-21T10:30:00+03:30` |
| 2 | 50 | 518 | `SRID=4326;POINT(51.4392 33.9749)` | `190.5` | `published` | `2026-12-21T15:45:00+03:30` |
| 3 | 50 | 520 | `SRID=4326;POINT(51.4450 33.9810)` | `45.0` | `rejected` | `2026-12-22T08:15:00+03:30` |

### `s7_damage_report_ref`
ارجاع به گزارش‌های آسیب دریافت‌شده از `S5` برای بازبینی وضعیت اثر و ارسال خبر تعطیلی به `S4` (`US-08` / `FR-08.1`).

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | `BIGINT` | کلید اصلی | شناسه رکورد داخلی |
| `site_id` | `BIGINT` | کلید خارجی به `s7_heritage_site` | اثر تاریخی مربوط |
| `external_damage_report_id` | `VARCHAR(128)` | یکتا، غیرخالی | شناسه گزارش آسیب در `S5` (برای جلوگیری از ثبت تکراری) |
| `new_site_status` | `VARCHAR(32)` | غیرخالی | وضعیت پیشنهادی اثر (`closed_restoration` / `closed_damage`) |
| `status` | `VARCHAR(32)` | غیرخالی | یکی از: `pending_review`، `published`، `rejected` |
| `rejection_reason` | `TEXT` | تهی‌پذیر | دلیل رد |
| `reviewed_by_user_id` | `BIGINT` | تهی‌پذیر | شناسه بازبین |
| `sent_to_s4` | `BOOLEAN` | غیرخالی، پیش‌فرض `false` | وضعیت ارسال رخداد تعطیلی به `S4` (صف ارسال مجدد) |
| `received_at` | `TIMESTAMPTZ` | غیرخالی | زمان دریافت از `S5` |
| `reviewed_at` | `TIMESTAMPTZ` | تهی‌پذیر | زمان بازبینی |

| `id` | `site_id` | `external_damage_report_id` | `new_site_status` | `status` | `sent_to_s4` | `received_at` |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 10 | `s5-dmg-440` | `closed_damage` | `published` | `true` | `2026-12-27T14:20:00+03:30` |
| 2 | 12 | `s5-dmg-445` | `closed_restoration` | `pending_review` | `false` | `2026-12-28T09:15:00+03:30` |

---

## قرارداد و داده

این بخش منبع هر فیلد پاسخ‌های قرارداد `contracts/s7/openapi.yaml` را در جدول‌های پایگاه داده نشان می‌دهد و پس از نهایی شدن نسخه `0.1.0` قرارداد به‌روزرسانی می‌شود.

| عملیات قرارداد | فیلد پاسخ | منبع در پایگاه داده |
| --- | --- | --- |
| `GET /heritage-sites/{id}` | `id`, `slug`, `title`, `site_type`, `national_reg_no`, `current_status`, `current_version`, `geom` / `approximate_geom` | `s7_heritage_site` |
| `GET /heritage-sites/{id}` | `place_id`, `encyclopedia_article_id` | `s7_heritage_site` (داده تکمیلی از `C1`/`C2`) |
| `GET /heritage-sites/{id}/visiting-info` | `visiting_hours`, `visiting_conditions`, `current_status` | `s7_heritage_site` |
| `GET /intangible-heritage` | `id`, `title`, `period_id`, `place_id`, `source_reference` | `s7_heritage_site` (`site_type = 'intangible'`) |
| `GET /periods` | `id`, `code`, `title`, `start_edtf`, `end_edtf` | `s7_period` |
| `GET /historical-names/match` | `name`, `period_id`, `place_id`, `site_id`, `certainty`, `date_edtf` | `s7_historical_name` |
| `POST /heritage-sites/nearby` | `id`, `title`, `site_type`, `geom` / `approximate_geom` | `s7_heritage_site` (پرس‌وجوی `PostGIS`) |
| `GET /archive-items` | `id`, `site_id`, `media_id`, `item_type`, `title`, `date_edtf`, `rights_status`, `status` | `s7_archive_item` |