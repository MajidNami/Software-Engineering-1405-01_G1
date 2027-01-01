---
team: s8b
doc: data-model
version: "0.1"
---

# طراحی داده سرویس روایت‌ها و گشت‌های مجازی (`S8B`)

این سند طراحی پایگاه داده اختصاصی سرویس `S8B` (تیم `314`) را بر اساس سند نیازمندی‌ها ([`srs.md`](../srs.md)) و قواعد فاز ۴ مشخص می‌کند. سرویس `S8B` دارای پایگاه داده PostgreSQL مستقل است و داده‌های سایر سرویس‌ها را صرفاً از طریق API یا رخدادها دریافت می‌کند.

---

## ۱. تصمیم‌های اصلی

1. **عدم نیاز به افزونه PostGIS در PostgreSQL:**
   سرویس `S8B` مسئول تحلیل‌های هندسی، مسیرهای چندضلعی، کاشی‌های برداری یا زمین‌مرجع کردن نقشه‌های قدیمی نیست (این موارد در مالکیت سرویس‌های `S1`، `S4`، `S6` و `S7` قرار دارند). در `S8B` صرفاً مختصات ساده کانون نقشه هر صحنه (`map_center_lat` و `map_center_lng` با نوع `DOUBLE PRECISION`) و زاویه‌های کروی (`yaw` و `pitch`) در گشت ۳۶۰ درجه ذخیره می‌شوند که با ستون‌های استاندارد PostgreSQL به‌طور کامل پشتیبانی می‌شوند (و در پاسخ‌های API طبق قرارداد مشترک به فرمت GeoJSON `[longitude, latitude]` برگردانده می‌شوند). بنابراین نیازی به نصب و نگهداری PostGIS وجود ندارد.

2. **راهبرد دریافت و نگهداری داده سرویس‌های دیگر (ترکیب فراخوانی زنده و Reference Snapshot در دیتابیس اختصاصی S8B):**
   * **در وضعیت پیش‌نویس (`draft`):** فهرست توقف‌های سفر اجراشده از `S2`، تاییدیه شناسه فایل‌های رسانه و صوت از `S5` و اطلاعات زنده مکان‌ها، آثار، دوره‌های تاریخی و مسیرها از `C1`، `C2`، `S1`، `S4`، `S6` و `S7` به‌صورت برخط دریافت و اعتبارسنجی می‌شوند. در جدول‌های `S8B` برای داده‌های خارجی تنها **شناسه یکتای سرویس مبدا** (مانند `author_user_id`، `place_id`، `s5_media_id` و `external_id`) **بدون کلید خارجی (FK)** نگهداری می‌شود.
   * **در لحظه انتشار (`published`) و طبق جمع‌بندی `OQ-08.1`:** برای تضمین تغییرناپذیری نسخه منتشرشده (`FR-08.1.4` و `FR-08.1.6`)، رعایت بودجه کارایی زیر ۳ ثانیه (`NFR-08.1`) و پایداری در برابر کندی یا قطعی سرویس‌های مرجع (`NFR-08.2` و `DE-08.1`)، یک خلاصه پایدار (`s8b_reference_snapshot`) در دیتابیس اختصاصی `S8B` ذخیره می‌شود. همچنین با دریافت رخدادهای تغییر/حذف (`s8b_processed_event`)، اعلان تغییر برای نویسنده (`s8b_change_notification`) بدون تغییر در نسخه منتشرشده ثبت می‌شود.
   * **رسانه‌های خام و کاشی‌های پردازش‌شده:** طبق مرز سرویس و `NFR-08.5`، فایل خام عکس، صوت و پانوراما فقط از طریق `S5` دریافت و نگهداری می‌شود و `S8B` تنها شناسه تاییدشده `S5` و مسیر کاشی‌های چندسطحی تولیدشده در فضای ذخیره اختصاصی خود را نگه می‌دارد.

3. **سیاست پشتیبان‌گیری (Backup):**
   * از پایگاه داده PostgreSQL اختصاصی `S8B` به‌صورت روزانه نسخه پشتیبان منطقی خودکار (`pg_dump`) همراه با آرشیو مداوم WAL جهت بازیابی لحظه‌ای (Point-in-Time Recovery) تهیه می‌شود.
   * از فضای ذخیره اشیاء مربوط به کاشی‌های چندسطحی پانورامای `S8B` نیز پشتیبان‌گیری دوره‌ای مجزا انجام می‌گیرد (رسانه‌های خام در `S5` پشتیبان‌گیری می‌شوند).

---

## ۲. نمودار ER

تمام نام‌گذاری‌ها با `snake_case` و پیشوند کد تیم (`s8b_`)، دارای کلید اصلی مستقل (`id`)، کلیدهای خارجی منحصراً میان جدول‌های `S8B`، نوع `TIMESTAMPTZ` برای زمان و `TEXT` برای متن‌های بلند، و تا **سطح نرمال سوم (3NF)** طراحی شده‌اند:
* گروه‌های تکراری و ویژگی‌های چندمقداری صحنه (لایه‌های فعال `S1`، آثار/اسناد `S7`، مسیرهای `S4`/`S6` و مقالات `C2`) به جدول نرمال‌شده `s8b_scene_reference` منتقل شده‌اند.
* فراداده و وضعیت پردازش هر پانوراما (`s8b_panorama`) از کاشی‌های چندسطحی آن (`s8b_panorama_tile`) تفکیک شده تا از تکرار وضعیت پردازش و محدوده زاویه در ردیف کاشی‌ها (نقض 2NF/3NF) جلوگیری شود.
* جدول `s8b_processed_event` برای تضمین تکراری‌ناپذیری (`Idempotency` در `NFR-08.3`) از جدول اعلان‌های نویسندگان (`s8b_change_notification`) جدا شده است.

```mermaid
erDiagram
    s8b_story {
        bigint id PK "NOT NULL"
        bigint author_user_id "NOT NULL, user in core (no FK)"
        bigint parent_story_id FK "NULL, previous published version"
        integer version_number "NOT NULL, >= 1"
        varchar story_type "NOT NULL: travelogue | thematic_story | virtual_tour"
        varchar title "NOT NULL"
        text summary "NULL"
        bigint origin_place_id "NULL, place in C1 (no FK)"
        bigint destination_place_id "NULL, place in C1 (no FK)"
        bigint source_trip_id "NULL, trip in S2 (no FK)"
        varchar status "NOT NULL: draft | under_review | published"
        bigint reviewer_user_id "NULL, reviewer in core (no FK)"
        text rejection_reason "NULL, set on review rejection"
        timestamptz published_at "NULL"
        timestamptz created_at "NOT NULL"
        timestamptz updated_at "NOT NULL"
    }

    s8b_scene {
        bigint id PK "NOT NULL"
        bigint story_id FK "NOT NULL"
        integer scene_order "NOT NULL, unique per story_id"
        varchar title "NOT NULL"
        text body_text "NULL"
        varchar scene_mode "NOT NULL: map_story | then_and_now | panorama_360"
        bigint place_id "NULL, place in C1 (no FK)"
        double_precision map_center_lat "NULL"
        double_precision map_center_lng "NULL"
        smallint map_zoom "NULL"
        bigint historical_period_id "NULL, period in S7 (no FK)"
        bigint old_s7_archive_id "NULL, then-photo in S7 (no FK)"
        bigint today_s5_media_id "NULL, now-photo in S5 (no FK)"
        timestamptz stop_visited_at "NULL, imported from S2"
        timestamptz created_at "NOT NULL"
        timestamptz updated_at "NOT NULL"
    }

    s8b_panorama {
        bigint id PK "NOT NULL"
        bigint scene_id FK "NOT NULL, UNIQUE"
        bigint s5_media_id "NOT NULL, media in S5 (no FK)"
        boolean is_partial "NOT NULL, incomplete 360 flag"
        double_precision yaw_min "NOT NULL"
        double_precision yaw_max "NOT NULL"
        double_precision pitch_min "NOT NULL"
        double_precision pitch_max "NOT NULL"
        double_precision initial_yaw "NOT NULL"
        double_precision initial_pitch "NOT NULL"
        varchar processing_status "NOT NULL: pending | processing | ready | failed"
        text error_message "NULL"
        timestamptz created_at "NOT NULL"
        timestamptz processed_at "NULL"
    }

    s8b_panorama_tile {
        bigint id PK "NOT NULL"
        bigint panorama_id FK "NOT NULL"
        smallint zoom_level "NOT NULL"
        varchar cube_face "NULL: front | back | left | right | up | down"
        integer tile_x "NOT NULL"
        integer tile_y "NOT NULL"
        text tile_path "NOT NULL, S8B object storage path"
        boolean is_base_level "NOT NULL, used for R&D preload strategy"
        timestamptz created_at "NOT NULL"
    }

    s8b_tour_link {
        bigint id PK "NOT NULL"
        bigint from_scene_id FK "NOT NULL"
        bigint to_scene_id FK "NOT NULL"
        double_precision yaw "NOT NULL"
        double_precision pitch "NOT NULL"
        double_precision target_yaw "NULL"
        double_precision target_pitch "NULL"
        varchar label "NULL"
        timestamptz created_at "NOT NULL"
    }

    s8b_tour_annotation {
        bigint id PK "NOT NULL"
        bigint scene_id FK "NOT NULL"
        bigint scene_reference_id FK "NULL, links hotspot to S7 item"
        double_precision yaw "NOT NULL"
        double_precision pitch "NOT NULL"
        varchar title "NOT NULL"
        text description "NULL"
        timestamptz created_at "NOT NULL"
    }

    s8b_memory {
        bigint id PK "NOT NULL"
        bigint story_id FK "NOT NULL"
        bigint scene_id FK "NULL, set if attached to specific scene"
        bigint author_user_id "NOT NULL, user in core (no FK)"
        varchar memory_type "NOT NULL: text | audio | text_and_audio"
        text text_content "NULL"
        bigint s5_audio_media_id "NULL, validated audio in S5 (no FK)"
        timestamptz created_at "NOT NULL"
    }

    s8b_scene_reference {
        bigint id PK "NOT NULL"
        bigint scene_id FK "NOT NULL"
        varchar provider_code "NOT NULL: C1 | C2 | S1 | S4 | S6 | S7"
        varchar resource_type "NOT NULL"
        varchar external_id "NOT NULL, ID in provider service (no FK)"
        varchar usage_role "NOT NULL: primary_subject | active_layer | then_and_now | route | annotation"
        timestamptz created_at "NOT NULL"
    }

    s8b_reference_snapshot {
        bigint id PK "NOT NULL"
        bigint scene_reference_id FK "NOT NULL, UNIQUE"
        varchar snapshot_title "NOT NULL"
        text snapshot_summary "NULL"
        jsonb snapshot_payload "NOT NULL, frozen reference payload"
        timestamptz captured_at "NOT NULL"
    }

    s8b_processed_event {
        bigint id PK "NOT NULL"
        varchar event_id UK "NOT NULL, idempotency key"
        varchar provider_code "NOT NULL: S1 | S4 | S6 | S7"
        varchar event_type "NOT NULL: updated | deleted | hidden"
        varchar resource_type "NOT NULL"
        varchar external_id "NOT NULL"
        timestamptz received_at "NOT NULL"
    }

    s8b_change_notification {
        bigint id PK "NOT NULL"
        bigint recipient_user_id "NOT NULL, story author in core (no FK)"
        bigint story_id FK "NOT NULL"
        bigint scene_reference_id FK "NOT NULL"
        bigint processed_event_id FK "NOT NULL"
        varchar change_type "NOT NULL: updated | deleted | hidden"
        text message "NOT NULL"
        boolean is_read "NOT NULL"
        timestamptz created_at "NOT NULL"
    }

    s8b_story ||--o{ s8b_story : "parent_story_id"
    s8b_story ||--o{ s8b_scene : "contains"
    s8b_scene ||--o| s8b_panorama : "has panorama"
    s8b_panorama ||--o{ s8b_panorama_tile : "sliced into"
    s8b_scene ||--o{ s8b_tour_link : "links from"
    s8b_scene ||--o{ s8b_tour_link : "links to"
    s8b_scene ||--o{ s8b_tour_annotation : "has annotation"
    s8b_scene_reference ||--o{ s8b_tour_annotation : "referenced by annotation"
    s8b_story ||--o{ s8b_memory : "has memory"
    s8b_scene ||--o{ s8b_memory : "attached to scene"
    s8b_scene ||--o{ s8b_scene_reference : "references external"
    s8b_scene_reference ||--o| s8b_reference_snapshot : "frozen snapshot"
    s8b_story ||--o{ s8b_change_notification : "alerts author"
    s8b_scene_reference ||--o{ s8b_change_notification : "affected reference"
    s8b_processed_event ||--o{ s8b_change_notification : "generates"
```

---

## ۳. توضیح جدول‌ها

### نام جدول: `s8b_story`

**توضیح کلی:** نگهداری اطلاعات اصلی هر روایت، سفرنامه مبدأ-مقصددار یا گشت مجازی ۳۶۰ درجه، چرخه وضعیت انتشار آن و ارتباط نسخه‌های جدید با نسخه منتشرشده قبلی.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | `BIGINT` | کلید اصلی | شناسه یکتای روایت |
| `author_user_id` | `BIGINT` | غیرخالی | شناسه کاربر نویسنده در هسته سامانه (بدون FK) |
| `parent_story_id` | `BIGINT` | کلید خارجی به `s8b_story` | شناسه نسخه منتشرشده قبلی هنگام ایجاد نسخه جدید (`FR-08.1.6`) |
| `version_number` | `INTEGER` | غیرخالی؛ `>= 1` | شماره نسخه روایت |
| `story_type` | `VARCHAR` | غیرخالی | نوع سند: `travelogue`، `thematic_story` یا `virtual_tour` |
| `title` | `VARCHAR` | غیرخالی | عنوان روایت یا گشت |
| `summary` | `TEXT` | — | خلاصه معرفی روایت |
| `origin_place_id` | `BIGINT` | — | شناسه مکان مبدأ در `C1` برای سفرنامه (بدون FK) |
| `destination_place_id` | `BIGINT` | — | شناسه مکان مقصد در `C1` برای سفرنامه (بدون FK) |
| `source_trip_id` | `BIGINT` | — | شناسه برنامه سفر اجراشده در `S2` در صورت وارد کردن (`US-01`) |
| `status` | `VARCHAR` | غیرخالی | وضعیت مدل حالت: `draft`، `under_review` یا `published` |
| `reviewer_user_id` | `BIGINT` | — | شناسه بازبین در هسته سامانه (بدون FK) |
| `rejection_reason` | `TEXT` | — | دلیل رد بازبینی در صورت بازگشت به `draft` (`FR-08.1.5`) |
| `published_at` | `TIMESTAMPTZ` | — | زمان انتشار نهایی |
| `created_at` | `TIMESTAMPTZ` | غیرخالی | زمان ایجاد |
| `updated_at` | `TIMESTAMPTZ` | غیرخالی | زمان آخرین تغییر |

**داده نمونه:**

| `id` | `author_user_id` | `parent_story_id` | `version_number` | `story_type` | `title` | `origin_place_id` | `destination_place_id` | `source_trip_id` | `status` | `published_at` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `101` | `42` | `NULL` | `1` | `travelogue` | سفر سه‌روزه تهران به کاشان | `1` | `15` | `88` | `published` | `2026-12-20T10:30:00+03:30` |
| `102` | `42` | `101` | `2` | `travelogue` | سفر سه‌روزه تهران به کاشان (نسخه ۲) | `1` | `15` | `88` | `draft` | `NULL` |
| `103` | `77` | `NULL` | `1` | `virtual_tour` | گشت ۳۶۰ درجه خانه طباطبایی‌ها | `NULL` | `NULL` | `NULL` | `under_review` | `NULL` |

---

### نام جدول: `s8b_scene`

**توضیح کلی:** نگهداری صحنه‌های مرتب هر روایت یا گشت، شامل تنظیمات کانون نقشه، قالب «دیروز و امروز» و مکان متناظر.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | `BIGINT` | کلید اصلی | شناسه یکتای صحنه |
| `story_id` | `BIGINT` | غیرخالی؛ کلید خارجی به `s8b_story` | روایت یا گشت والد |
| `scene_order` | `INTEGER` | غیرخالی؛ یکتا با `story_id` | ترتیب نمایش صحنه در روایت |
| `title` | `VARCHAR` | غیرخالی | عنوان صحنه |
| `body_text` | `TEXT` | — | متن روایی صحنه |
| `scene_mode` | `VARCHAR` | غیرخالی | نوع صحنه: `map_story`، `then_and_now` یا `panorama_360` |
| `place_id` | `BIGINT` | — | شناسه مکان در `C1` برای توقف‌ها (`US-01`, `US-08`) |
| `map_center_lat` | `DOUBLE PRECISION` | — | عرض جغرافیایی کانون نقشه |
| `map_center_lng` | `DOUBLE PRECISION` | — | طول جغرافیایی کانون نقشه |
| `map_zoom` | `SMALLINT` | — | سطح بزرگ‌نمایی نقشه |
| `historical_period_id` | `BIGINT` | — | شناسه دوره تاریخی در `S7` (`US-02`) |
| `old_s7_archive_id` | `BIGINT` | — | شناسه عکس قدیمی زمین‌مرجع‌شده در `S7` |
| `today_s5_media_id` | `BIGINT` | — | شناسه عکس نمای امروز تاییدشده در `S5` |
| `stop_visited_at` | `TIMESTAMPTZ` | — | زمان بازدید توقف واردشده از `S2` |
| `created_at` | `TIMESTAMPTZ` | غیرخالی | زمان ایجاد |
| `updated_at` | `TIMESTAMPTZ` | غیرخالی | زمان آخرین تغییر |

**داده نمونه:**

| `id` | `story_id` | `scene_order` | `title` | `scene_mode` | `place_id` | `map_center_lat` | `map_center_lng` | `map_zoom` | `historical_period_id` | `old_s7_archive_id` | `today_s5_media_id` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `201` | `101` | `1` | حیاط خانه طباطبایی‌ها | `then_and_now` | `305` | `33.9746` | `51.4391` | `16` | `4` | `901` | `5501` |
| `202` | `101` | `2` | باغ فین کاشان | `map_story` | `306` | `33.9463` | `51.3728` | `15` | `2` | `NULL` | `NULL` |
| `203` | `103` | `1` | تالار آینه | `panorama_360` | `305` | `33.9746` | `51.4391` | `18` | `4` | `NULL` | `NULL` |

---

### نام جدول: `s8b_panorama`

**توضیح کلی:** نگهداری فراداده پانورامای متصل به صحنه گشت، وضعیت پردازش پس‌زمینه و بازه زاویه برای پانوراماهای ناقص (`FR-08.3.1` و `FR-08.3.2`).

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | `BIGINT` | کلید اصلی | شناسه یکتای پانوراما |
| `scene_id` | `BIGINT` | غیرخالی؛ یکتا؛ کلید خارجی به `s8b_scene` | صحنه متصل به پانوراما |
| `s5_media_id` | `BIGINT` | غیرخالی | شناسه فایل پانورامای تاییدشده در `S5` (بدون FK) |
| `is_partial` | `BOOLEAN` | غیرخالی | آیا پانوراما ناقص (کمتر از ۳۶۰ درجه) است |
| `yaw_min` | `DOUBLE PRECISION` | غیرخالی | حداقل زاویه افقی قابل گردش |
| `yaw_max` | `DOUBLE PRECISION` | غیرخالی | حداکثر زاویه افقی قابل گردش |
| `pitch_min` | `DOUBLE PRECISION` | غیرخالی | حداقل زاویه عمودی قابل گردش |
| `pitch_max` | `DOUBLE PRECISION` | غیرخالی | حداکثر زاویه عمودی قابل گردش |
| `initial_yaw` | `DOUBLE PRECISION` | غیرخالی | زاویه افقی شروع نمایش |
| `initial_pitch` | `DOUBLE PRECISION` | غیرخالی | زاویه عمودی شروع نمایش |
| `processing_status` | `VARCHAR` | غیرخالی | وضعیت پردازش: `pending`، `processing`، `ready` یا `failed` |
| `error_message` | `TEXT` | — | پیام خطا در صورت خرابی فایل (`US-03` مسیر `2a`) |
| `created_at` | `TIMESTAMPTZ` | غیرخالی | زمان ثبت |
| `processed_at` | `TIMESTAMPTZ` | — | زمان اتمام پردازش |

**داده نمونه:**

| `id` | `scene_id` | `s5_media_id` | `is_partial` | `yaw_min` | `yaw_max` | `pitch_min` | `pitch_max` | `processing_status` | `error_message` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `301` | `203` | `5610` | `false` | `-180.0` | `180.0` | `-90.0` | `90.0` | `ready` | `NULL` |
| `302` | `204` | `5611` | `true` | `-65.0` | `65.0` | `-30.0` | `35.0` | `ready` | `NULL` |
| `303` | `205` | `5612` | `false` | `-180.0` | `180.0` | `-90.0` | `90.0` | `failed` | `Corrupt EXIF / invalid equirectangular header` |

---

### نام جدول: `s8b_panorama_tile`

**توضیح کلی:** نگهداری کاشی‌های چندسطحی تولیدشده از هر پانوراما در فضای ذخیره اختصاصی `S8B` (`FR-08.3.1` و `FR-08.5.1`).

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | `BIGINT` | کلید اصلی | شناسه ردیف کاشی |
| `panorama_id` | `BIGINT` | غیرخالی؛ کلید خارجی به `s8b_panorama` | پانورامای مبدا |
| `zoom_level` | `SMALLINT` | غیرخالی | سطح بزرگ‌نمایی کاشی |
| `cube_face` | `VARCHAR` | — | وجه مکعب (`front`, `back`, `left`, `right`, `up`, `down`) |
| `tile_x` | `INTEGER` | غیرخالی | مختصات افقی کاشی |
| `tile_y` | `INTEGER` | غیرخالی | مختصات عمودی کاشی |
| `tile_path` | `TEXT` | غیرخالی | مسیر فایل کاشی در فضای ذخیره `S8B` |
| `is_base_level` | `BOOLEAN` | غیرخالی | آیا جزو کاشی‌های پایه برای پیش‌بارگذاری صحنه اول است (`FR-08.5.1`) |
| `created_at` | `TIMESTAMPTZ` | غیرخالی | زمان تولید کاشی |

**داده نمونه:**

| `id` | `panorama_id` | `zoom_level` | `cube_face` | `tile_x` | `tile_y` | `tile_path` | `is_base_level` | `created_at` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `401` | `301` | `0` | `front` | `0` | `0` | `/tiles/301/0/front/0_0.webp` | `true` | `2026-12-20T11:05:00+03:30` |
| `402` | `301` | `2` | `front` | `1` | `2` | `/tiles/301/2/front/1_2.webp` | `false` | `2026-12-20T11:05:02+03:30` |

---

### نام جدول: `s8b_tour_link`

**توضیح کلی:** نگهداری یال‌های جهت‌دار گراف گشت مجازی ۳۶۰ درجه برای حرکت بین صحنه‌ها (`US-03`).

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | `BIGINT` | کلید اصلی | شناسه پیوند جهت‌دار |
| `from_scene_id` | `BIGINT` | غیرخالی؛ کلید خارجی به `s8b_scene` | صحنه مبدا |
| `to_scene_id` | `BIGINT` | غیرخالی؛ کلید خارجی به `s8b_scene` | صحنه مقصد |
| `yaw` | `DOUBLE PRECISION` | غیرخالی | زاویه افقی قرارگیری فلش در صحنه مبدا |
| `pitch` | `DOUBLE PRECISION` | غیرخالی | زاویه عمودی قرارگیری فلش در صحنه مبدا |
| `target_yaw` | `DOUBLE PRECISION` | — | زاویه نگاه اولیه پس از ورود به صحنه مقصد |
| `target_pitch` | `DOUBLE PRECISION` | — | زاویه عمودی نگاه پس از ورود به صحنه مقصد |
| `label` | `VARCHAR` | — | برچسب راهنمای حرکت |
| `created_at` | `TIMESTAMPTZ` | غیرخالی | زمان ایجاد |

**داده نمونه:**

| `id` | `from_scene_id` | `to_scene_id` | `yaw` | `pitch` | `target_yaw` | `target_pitch` | `label` | `created_at` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `501` | `203` | `204` | `45.5` | `-5.0` | `0.0` | `0.0` | ورود به حیاط بیرونی | `2026-12-20T11:15:00+03:30` |
| `502` | `204` | `203` | `-135.0` | `-2.0` | `180.0` | `0.0` | بازگشت به تالار آینه | `2026-12-20T11:16:00+03:30` |

---

### نام جدول: `s8b_tour_annotation`

**توضیح کلی:** نگهداری نشانه‌های توضیحی روی اشیاء در صحنه‌های ۳۶۰ درجه و اتصال آن‌ها به شناسنامه‌ها یا اسناد `S7` (`US-03`).

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | `BIGINT` | کلید اصلی | شناسه نشانه توضیحی |
| `scene_id` | `BIGINT` | غیرخالی؛ کلید خارجی به `s8b_scene` | صحنه میزبان نشانه |
| `scene_reference_id` | `BIGINT` | کلید خارجی به `s8b_scene_reference` | ارجاع اختیاری به اثر یا سند `S7` |
| `yaw` | `DOUBLE PRECISION` | غیرخالی | زاویه افقی نشانه روی پانوراما |
| `pitch` | `DOUBLE PRECISION` | غیرخالی | زاویه عمودی نشانه روی پانوراما |
| `title` | `VARCHAR` | غیرخالی | عنوان نشانه توضیحی |
| `description` | `TEXT` | — | متن توضیح نشانه |
| `created_at` | `TIMESTAMPTZ` | غیرخالی | زمان ثبت |

**داده نمونه:**

| `id` | `scene_id` | `scene_reference_id` | `yaw` | `pitch` | `title` | `description` | `created_at` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `601` | `203` | `802` | `12.0` | `18.5` | گچ‌بری سقف تالار | گچ‌بری دوره قاجار با نقوش اسلیمی | `2026-12-20T11:20:00+03:30` |
| `602` | `203` | `NULL` | `-70.0` | `-4.0` | پنجره‌های ارسی | شیشه‌های رنگی جهت کنترل نور تابستان | `2026-12-20T11:22:00+03:30` |

---

### نام جدول: `s8b_memory`

**توضیح کلی:** نگهداری خاطرات متنی یا صوتی ثبت‌شده توسط کاربران متصل به یک روایت یا صحنه (`US-04` و `FR-08.3.3`).

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | `BIGINT` | کلید اصلی | شناسه یکتای خاطره |
| `story_id` | `BIGINT` | غیرخالی؛ کلید خارجی به `s8b_story` | روایت یا گشت مرتبط |
| `scene_id` | `BIGINT` | کلید خارجی به `s8b_scene` | صحنه مرتبط (در صورت اتصال به کل گشت می‌تواند `NULL` باشد) |
| `author_user_id` | `BIGINT` | غیرخالی | شناسه کاربر ثبت‌کننده در هسته (بدون FK) |
| `memory_type` | `VARCHAR` | غیرخالی | نوع خاطره: `text`، `audio` یا `text_and_audio` |
| `text_content` | `TEXT` | — | متن خاطره |
| `s5_audio_media_id` | `BIGINT` | — | شناسه فایل صوتی تاییدشده در `S5` (بدون FK) |
| `created_at` | `TIMESTAMPTZ` | غیرخالی | زمان ثبت خاطره |

**داده نمونه:**

| `id` | `story_id` | `scene_id` | `author_user_id` | `memory_type` | `text_content` | `s5_audio_media_id` | `created_at` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `701` | `101` | `201` | `91` | `text` | صدای فواره حیاط در بعدازظهرهای تابستان آرامش عجیبی داشت. | `NULL` | `2026-12-21T16:10:00+03:30` |
| `702` | `103` | `203` | `95` | `audio` | `NULL` | `5804` | `2026-12-21T17:00:00+03:30` |

---

### نام جدول: `s8b_scene_reference`

**توضیح کلی:** جدول نرمال‌شده ارجاع‌های هر صحنه به داده‌های سرویس‌های بیرونی (`C1`، `C2`، `S1`، `S4`، `S6` و `S7`) برای حفظ سطح 3NF و پشتیبانی از جست‌وجوی معکوس رخدادها (`US-07` و قرارداد `S7`).

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | `BIGINT` | کلید اصلی | شناسه ارجاع |
| `scene_id` | `BIGINT` | غیرخالی؛ کلید خارجی به `s8b_scene` | صحنه ارجاع‌دهنده |
| `provider_code` | `VARCHAR` | غیرخالی | کد سرویس مالک: `C1`, `C2`, `S1`, `S4`, `S6`, `S7` |
| `resource_type` | `VARCHAR` | غیرخالی | نوع موجودیت در سرویس مبدا (مانند `heritage_site`, `map_layer`) |
| `external_id` | `VARCHAR` | غیرخالی | شناسه موجودیت در سرویس مالک (بدون FK) |
| `usage_role` | `VARCHAR` | غیرخالی | نقش در صحنه: `primary_subject`, `active_layer`, `then_and_now`, `route`, `annotation` |
| `created_at` | `TIMESTAMPTZ` | غیرخالی | زمان ثبت ارجاع |

**داده نمونه:**

| `id` | `scene_id` | `provider_code` | `resource_type` | `external_id` | `usage_role` | `created_at` |
| --- | --- | --- | --- | --- | --- | --- |
| `801` | `201` | `S1` | `map_layer` | `12` | `active_layer` | `2026-12-20T09:40:00+03:30` |
| `802` | `203` | `S7` | `heritage_site` | `409` | `annotation` | `2026-12-20T11:19:00+03:30` |
| `803` | `202` | `C2` | `encyclopedia_article` | `64` | `primary_subject` | `2026-12-20T09:50:00+03:30` |

---

### نام جدول: `s8b_reference_snapshot`

**توضیح کلی:** نگهداری خلاصه پایدار ارجاع‌های خارجی ذخیره‌شده در لحظه انتشار روایت در دیتابیس اختصاصی `S8B` (`FR-08.1.4`، `NFR-08.2` و `OQ-08.1`).

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | `BIGINT` | کلید اصلی | شناسه خلاصه ارجاع |
| `scene_reference_id` | `BIGINT` | غیرخالی؛ یکتا؛ کلید خارجی به `s8b_scene_reference` | ارجاع متناظر |
| `snapshot_title` | `VARCHAR` | غیرخالی | عنوان خلاصه‌شده منبع در لحظه انتشار |
| `snapshot_summary` | `TEXT` | — | متن خلاصه منبع در لحظه انتشار |
| `snapshot_payload` | `JSONB` | غیرخالی | داده ساخت‌یافته مسدودشده از پاسخ سرویس مبدا |
| `captured_at` | `TIMESTAMPTZ` | غیرخالی | زمان ثبت snapshot |

**داده نمونه:**

| `id` | `scene_reference_id` | `snapshot_title` | `snapshot_summary` | `snapshot_payload` | `captured_at` |
| --- | --- | --- | --- | --- | --- |
| `901` | `801` | لایه آثار تاریخی کاشان | لایه برداری آثار ثبت ملی دوره قاجار | `{"layer_code": "qajar_sites", "version": "1.2"}` | `2026-12-20T10:30:00+03:30` |
| `902` | `803` | مقاله باغ فین | باغ تاریخی دوره صفویه در کاشان | `{"article_id": 64, "excerpt": "باغ فین یکی از..."}` | `2026-12-20T10:30:00+03:30` |

---

### نام جدول: `s8b_processed_event`

**توضیح کلی:** ثبت شناسه یکتای رخدادهای دریافتی از سرویس‌های مرجع برای تضمین پردازش تکراری‌ناپذیر (`Idempotency` در `NFR-08.3`).

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | `BIGINT` | کلید اصلی | شناسه ردیف |
| `event_id` | `VARCHAR` | غیرخالی؛ یکتا | شناسه یکتای رخداد ارسالی از سرویس مبدا |
| `provider_code` | `VARCHAR` | غیرخالی | کد سرویس فرستنده: `S1`, `S4`, `S6`, `S7` |
| `event_type` | `VARCHAR` | غیرخالی | نوع رخداد: `updated`, `deleted`, `hidden` |
| `resource_type` | `VARCHAR` | غیرخالی | نوع موجودیت تغییریافته |
| `external_id` | `VARCHAR` | غیرخالی | شناسه موجودیت تغییریافته در سرویس مبدا |
| `received_at` | `TIMESTAMPTZ` | غیرخالی | زمان دریافت رخداد |

**داده نمونه:**

| `id` | `event_id` | `provider_code` | `event_type` | `resource_type` | `external_id` | `received_at` |
| --- | --- | --- | --- | --- | --- | --- |
| `1001` | `s7-evt-20261225-001` | `S7` | `updated` | `heritage_site` | `409` | `2026-12-25T14:00:00+03:30` |
| `1002` | `s4-evt-20261226-019` | `S4` | `deleted` | `trail_recorded` | `72` | `2026-12-26T09:12:00+03:30` |

---

### نام جدول: `s8b_change_notification`

**توضیح کلی:** ثبت اعلان‌های تغییر یا حذف محتوای ارجاع‌شده برای نویسندگان روایت‌های منتشرشده بدون تغییر دادن نسخه منتشرشده فعلی (`FR-08.4.1`).

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | `BIGINT` | کلید اصلی | شناسه اعلان |
| `recipient_user_id` | `BIGINT` | غیرخالی | شناسه نویسنده روایت در هسته سامانه (بدون FK) |
| `story_id` | `BIGINT` | غیرخالی؛ کلید خارجی به `s8b_story` | روایت منتشرشده متاثر |
| `scene_reference_id` | `BIGINT` | غیرخالی؛ کلید خارجی به `s8b_scene_reference` | ارجاع متاثر |
| `processed_event_id` | `BIGINT` | غیرخالی؛ کلید خارجی به `s8b_processed_event` | رخداد منشا اعلان |
| `change_type` | `VARCHAR` | غیرخالی | نوع تغییر: `updated`, `deleted`, `hidden` |
| `message` | `TEXT` | غیرخالی | متن اعلان برای نویسنده |
| `is_read` | `BOOLEAN` | غیرخالی | وضعیت خوانده شدن اعلان |
| `created_at` | `TIMESTAMPTZ` | غیرخالی | زمان ایجاد اعلان |

**داده نمونه:**

| `id` | `recipient_user_id` | `story_id` | `scene_reference_id` | `processed_event_id` | `change_type` | `message` | `is_read` | `created_at` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `1101` | `77` | `103` | `802` | `1001` | `updated` | اطلاعات اثر تاریخی ارجاع‌شده در `S7` (شناسه 409) به‌روزرسانی شد. | `false` | `2026-12-25T14:00:01+03:30` |

---

## ۴. قرارداد و داده

<!-- این بخش در تسک S8-5 پس از نوشتن قرارداد OpenAPI در contracts/s8b/openapi.yaml تکمیل می‌شود. -->
