# Data Model — S1 Atlas & Discovery

## ۱. تصمیم‌های اصلی

| موضوع | تصمیم | دلیل |
| --- | --- | --- |
| امکانات PostgreSQL | `pg_trgm` و نمایه GIN؛ `PostGIS` لازم نیست | تنها داده مکانی ذخیره‌شده مختصات نقطه آیتم‌های نمایه است؛ کار هندسی روی داده دریافتی در کد سرویس انجام می‌شود |
| داده سرویس‌های دیگر | هر بار از مالک خوانده می‌شود و نسخه‌ای نگه داشته نمی‌شود (لایه، مرز، مکان، دوره، نام تاریخی، امتیاز) | داده همیشه تازه و طراحی ساده است؛ هزینه آن وابستگی به در دسترس بودن مالک است (`DE-04`) |
| استثنا: نمایه جستجو | `s1_content_event` و `s1_search_item` ذخیره می‌شوند | شرح فاز ۲ ساخت نمایه از رخدادها و بازسازی آن را خواسته است و جستجوی یکپارچه بدون نمایه ممکن نیست |
| حافظه نهان | نداریم؛ در پایان پروژه در صورت نیاز Redis (`DE-11`) | اول اندازه‌گیری با `NFR-01.1` و `NFR-03.1` |
| داده نقشه | GeoJSON ساخته‌شده در لحظه درخواست؛ ذخیره نمی‌شود | `DE-12` |
| داده کاربر | هیچ شناسه، موقعیت یا گذرواژه‌ای ذخیره نمی‌شود | `NFR-03.2` |
| پشتیبان‌گیری | `pg_dump` روزانه، نگهداری ۷ نسخه، آزمون بازیابی یک بار در هر فاز | دفتر رخدادها منبع بازسازی نمایه است و باید حتماً در پشتیبان باشد (`DE-08`) |

## ۲. نمودار ER

```mermaid
erDiagram
    s1_theme ||--o{ s1_layer_contract_version : classifies
    s1_layer ||--o{ s1_layer_contract_version : has
    s1_layer_contract_version ||--|{ s1_layer_field : defines
    s1_layer_contract_version ||--o{ s1_layer_invalid_field : rejected_for
    s1_index_generation ||--o{ s1_search_item : contains
    s1_content_event ||--o{ s1_search_item : "last applied"
    s1_theme {
        bigint id PK
        varchar code UK
        varchar title_fa
    }
    s1_layer {
        bigint id PK
        varchar code UK
        varchar owner_service
        varchar status
        text rejection_reason
        timestamptz created_at
    }
    s1_layer_contract_version {
        bigint id PK
        bigint layer_id FK
        integer major
        integer minor
        varchar title_fa
        bigint theme_id FK
        text data_url
        jsonb style
        date valid_from
        date valid_to
        boolean is_current
        timestamptz accepted_at
    }
    s1_layer_invalid_field {
        bigint id PK
        bigint contract_version_id FK
        varchar field_name
    }
    s1_layer_field {
        bigint id PK
        bigint contract_version_id FK
        varchar name
        varchar data_type
        varchar role
    }
    s1_content_event {
        bigint id PK
        varchar source_service
        varchar item_type
        varchar source_item_id
        bigint item_version
        varchar action
        varchar title
        text body
        text detail_url
        bigint place_id
        double lon
        double lat
        timestamptz received_at
    }
    s1_rejected_event {
        bigint id PK
        varchar source_service
        text reason
        jsonb payload
        timestamptz received_at
    }
    s1_index_generation {
        bigint id PK
        varchar status
        timestamptz started_at
        timestamptz finished_at
        text error
    }
    s1_search_item {
        bigint id PK
        bigint generation_id FK
        bigint last_event_id FK
        varchar status
        varchar item_key
        varchar title_normalized
        text body_normalized
    }
    s1_synonym {
        bigint id PK
        varchar term
        varchar synonym
    }
```

شناسه‌های سرویس‌های دیگر (`place_id`، `source_item_id`، `owner_service`) کلید خارجی ندارند. طراحی تا ۳NF است؛ ستون‌های `*_normalized` داده مشتق‌شده‌ای‌اند که فقط برای نمایه جستجو نگه داشته می‌شوند.

## ۳. توضیح جدول‌ها

### `s1_theme`

موضوع‌های نوار موضوع.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | PK | شناسه |
| `code` | VARCHAR(30) | NOT NULL, UNIQUE | کد موضوع |
| `title_fa` | VARCHAR(100) | NOT NULL | عنوان فارسی |

داده نمونه:

| `id` | `code` | `title_fa` |
| --- | --- | --- |
| 1 | history | تاریخ |
| 2 | nature | طبیعت |

### `s1_layer`

هر لایه ثبت‌شده و وضعیت فعلی آن.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | PK | شناسه لایه |
| `code` | VARCHAR(60) | NOT NULL, UNIQUE | شناسه یکتای متنی |
| `owner_service` | VARCHAR(4) | NOT NULL | کد سرویس مالک |
| `status` | VARCHAR(20) | NOT NULL, CHECK (pending_validation, active, rejected, deleted) | مدل حالت |
| `rejection_reason` | TEXT | NULL | دلیل رد |
| `created_at` | TIMESTAMPTZ | NOT NULL | زمان ثبت |

داده نمونه:

| `id` | `code` | `owner_service` | `status` | `rejection_reason` | `created_at` |
| --- | --- | --- | --- | --- | --- |
| 1 | heritage-sites | S7 | active | NULL | 2027-01-02T09:00:00+03:30 |
| 2 | trails | S4 | active | NULL | 2027-01-02T09:30:00+03:30 |
| 3 | draft-events | S3 | rejected | فیلدهای style و theme نامعتبرند | 2027-01-03T10:15:00+03:30 |

### `s1_layer_contract_version`

نسخه‌های قرارداد هر لایه (FR-08). حداکثر یک نسخه فعال دارد. قرارداد پذیرفته‌شده (accepted_at غیر تهی) با CHECK باید همه فیلدهای اجباری را داشته باشد؛ قرارداد ردشده می‌تواند ناقص باشد (FR-06.3).

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | PK | شناسه |
| `layer_id` | BIGINT | NOT NULL, FK → s1_layer | لایه |
| `major` | INTEGER | NULL, CHECK >= 0 | بخش اصلی نسخه |
| `minor` | INTEGER | NULL, CHECK >= 0; UNIQUE (layer_id, major, minor) | بخش فرعی |
| `title_fa` | VARCHAR(150) | NULL (فقط در قرارداد ردشده) | عنوان |
| `theme_id` | BIGINT | NULL, FK → s1_theme | موضوع |
| `data_url` | TEXT | NULL | نشانی داده |
| `style` | JSONB | NULL | رنگ، نماد و قاعده نمایش (یک سند یکپارچه) |
| `valid_from` | DATE | NULL | آغاز اعتبار |
| `valid_to` | DATE | NULL | پایان اعتبار |
| `is_current` | BOOLEAN | NOT NULL; یکتای جزئی روی layer_id | نسخه فعال |
| `accepted_at` | TIMESTAMPTZ | NULL | زمان پذیرش |

داده نمونه:

| `id` | `layer_id` | `major` | `minor` | `title_fa` | `theme_id` | `data_url` | `style` | `valid_from` | `valid_to` | `is_current` | `accepted_at` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 11 | 1 | 1 | 0 | آثار تاریخی | 1 | `https://s7.example/layers/sites` | {"color":"#8B4513"} | 2027-01-01 | NULL | false | 2027-01-02T09:00:00+03:30 |
| 12 | 1 | 1 | 1 | آثار تاریخی | 1 | `https://s7.example/layers/sites` | {"color":"#8B4513"} | 2027-01-01 | NULL | true | 2027-01-03T11:00:00+03:30 |
| 13 | 3 | NULL | NULL | رویدادها | NULL | `https://s3.example/layers/events` | NULL | 2027-01-01 | NULL | false | NULL |

### `s1_layer_invalid_field`

فیلدهای نادرست قرارداد ردشده (FR-06.3).

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | PK | شناسه |
| `contract_version_id` | BIGINT | NOT NULL, FK → s1_layer_contract_version | نسخه ردشده |
| `field_name` | VARCHAR(60) | NOT NULL; UNIQUE (contract_version_id, field_name) | نام فیلد نادرست |

داده نمونه:

| `id` | `contract_version_id` | `field_name` |
| --- | --- | --- |
| 1 | 13 | style |
| 2 | 13 | theme |

### `s1_layer_field`

طرح‌واره هر نسخه قرارداد؛ هر فیلد یک ردیف (۱NF).

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | PK | شناسه |
| `contract_version_id` | BIGINT | NOT NULL, FK → s1_layer_contract_version | نسخه |
| `name` | VARCHAR(60) | NOT NULL; UNIQUE (contract_version_id, name) | نام فیلد |
| `data_type` | VARCHAR(20) | NOT NULL, CHECK (string, integer, number, boolean, date) | نوع |
| `role` | VARCHAR(10) | NOT NULL, CHECK (none, season, time_from, time_to) | فیلد فصل یا زمان |

داده نمونه:

| `id` | `contract_version_id` | `name` | `data_type` | `role` |
| --- | --- | --- | --- | --- |
| 31 | 12 | title | string | none |
| 32 | 12 | built_year | integer | time_from |

### `s1_content_event`

دفتر رخدادهای معتبر (FR-09.6)؛ منبع بازسازی نمایه (DE-08).

در `publishContentEvent`، فیلدهای `type`، `item_id` و `version` به‌ترتیب به `item_type`، `source_item_id` و `item_version` نگاشت می‌شوند. برای هر ترکیب `(source_service, item_type, source_item_id)`، مقایسه نسخه و ثبت رخداد باید اتمی باشد. اگر نسخه ورودی از بیشترین نسخه پذیرفته‌شده (حتی پس از حذف) بزرگ‌تر نباشد، نتیجه `ignored` است و رخداد در هیچ‌یک از دو جدول ثبت نمی‌شود.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | PK | شناسه |
| `source_service` | VARCHAR(4) | NOT NULL | سرویس فرستنده |
| `item_type` | VARCHAR(20) | NOT NULL, CHECK (place, monument, document, route, event, story) | نوع |
| `source_item_id` | VARCHAR(80) | NOT NULL | شناسه آیتم |
| `item_version` | BIGINT | NOT NULL, CHECK (item_version >= 1); UNIQUE (source_service, item_type, source_item_id, item_version) | نسخه (idempotency) |
| `action` | VARCHAR(10) | NOT NULL, CHECK (created, updated, deleted) | عمل |
| `title` | VARCHAR(300) | CHECK (action = 'deleted' OR title IS NOT NULL) | عنوان |
| `body` | TEXT | NULL | متن |
| `detail_url` | TEXT | NULL | پیوند جزئیات |
| `place_id` | BIGINT | NULL | مکان |
| `lon` | DOUBLE PRECISION | NULL, CHECK -180..180 | طول جغرافیایی |
| `lat` | DOUBLE PRECISION | NULL, CHECK -90..90 | عرض جغرافیایی |
| `received_at` | TIMESTAMPTZ | NOT NULL | دریافت |

داده نمونه:

| `id` | `source_service` | `item_type` | `source_item_id` | `item_version` | `action` | `title` | `body` | `detail_url` | `place_id` | `lon` | `lat` | `received_at` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | S7 | monument | h-12 | 1 | created | خانه طباطبایی‌ها | خانه‌ای قاجاری در کاشان | /heritage-sites/h-12 | 4821 | 51.4363 | 33.9850 | 2027-01-04T10:00:00+03:30 |
| 2 | S8 | story | st-5 | 3 | deleted | NULL | NULL | NULL | NULL | NULL | NULL | 2027-01-04T11:00:00+03:30 |

### `s1_rejected_event`

رخدادهای نامعتبر (FR-09.5).

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | PK | شناسه |
| `source_service` | VARCHAR(4) | NULL | فرستنده |
| `reason` | TEXT | NOT NULL | دلیل |
| `payload` | JSONB | NOT NULL | بدنه خام |
| `received_at` | TIMESTAMPTZ | NOT NULL | دریافت |

داده نمونه:

| `id` | `source_service` | `reason` | `payload` | `received_at` |
| --- | --- | --- | --- | --- |
| 1 | S3 | item_id is missing | {"source_service":"S3","type":"event","version":1,"action":"created","title":"جشنواره بهاری"} | 2027-01-04T10:05:00+03:30 |
| 2 | S7 | version is missing | {"source_service":"S7","type":"monument","item_id":"h-1","action":"created","title":"خانه تاریخی"} | 2027-01-04T10:06:00+03:30 |

### `s1_index_generation`

نسل‌های نمایه برای بازسازی بدون قطعی (FR-10).

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | PK | نسل |
| `status` | VARCHAR(10) | NOT NULL, CHECK (building, active, retired, failed); یکتای جزئی برای active | وضعیت |
| `started_at` | TIMESTAMPTZ | NOT NULL | شروع |
| `finished_at` | TIMESTAMPTZ | NULL | پایان |
| `error` | TEXT | NULL | خطای بازسازی |

داده نمونه:

| `id` | `status` | `started_at` | `finished_at` | `error` |
| --- | --- | --- | --- | --- |
| 1 | retired | 2027-01-02T08:00:00+03:30 | 2027-01-02T08:01:00+03:30 | NULL |
| 2 | active | 2027-01-03T08:00:00+03:30 | 2027-01-03T08:01:00+03:30 | NULL |

### `s1_search_item`

نمایه جستجو؛ وضعیت فعلی هر آیتم در هر نسل.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | PK | شناسه |
| `generation_id` | BIGINT | NOT NULL, FK → s1_index_generation | نسل |
| `last_event_id` | BIGINT | NOT NULL, FK → s1_content_event | آخرین رخداد اعمال‌شده (منبع نوع، شناسه، نسخه و متن اصلی) |
| `status` | VARCHAR(10) | NOT NULL, CHECK (indexed, deleted) | حالت آیتم |
| `item_key` | VARCHAR(120) | NOT NULL; UNIQUE (generation_id, item_key) | سرویس:نوع:شناسه |
| `title_normalized` | VARCHAR(300) | NULL, GIN trgm | عنوان یکدست‌شده |
| `body_normalized` | TEXT | NULL, GIN tsvector | متن یکدست‌شده |

داده نمونه:

| `id` | `generation_id` | `last_event_id` | `status` | `item_key` | `title_normalized` | `body_normalized` |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 2 | 1 | indexed | S7:monument:h-12 | خانه طباطبایی ها | خانه ای قاجاری در کاشان |
| 2 | 2 | 2 | deleted | S8:story:st-5 | NULL | NULL |

### `s1_synonym`

مترادف‌ها برای روش دوم رتبه‌بندی (FR-13.3).

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | PK | شناسه |
| `term` | VARCHAR(100) | NOT NULL | واژه |
| `synonym` | VARCHAR(100) | NOT NULL; UNIQUE (term, synonym) | مترادف |

داده نمونه:

| `id` | `term` | `synonym` |
| --- | --- | --- |
| 1 | مسجد | مزگت |
| 2 | کاروانسرا | رباط |

## ۴. قرارداد و داده

| عملیات | فیلدهای پاسخ | منبع |
| --- | --- | --- |
| listRecommendedPlaces | region_id | ورودی درخواست؛ مرز از C1 در لحظه درخواست |
| listRecommendedPlaces | place_id, name, location | از C1 و لایه‌های مالکان در لحظه درخواست؛ ذخیره نمی‌شود |
| listRecommendedPlaces | rating, review_count, rated | از S5 در لحظه درخواست؛ ذخیره نمی‌شود |
| searchRegions | id, name, level, parent_id, center | از C1 در لحظه درخواست |
| search | item_id, type, source_service, title, detail_url, location (lon, lat), place_id | s1_search_item + s1_content_event |
| search | historical_match.name, period, certainty | از API تطبیق نام S7 در لحظه درخواست |
| search | count, next, previous, notices | محاسبه‌شده |
| listLayers / getLayer | id, code, owner_service, status, rejection_reason | s1_layer |
| listLayers / getLayer | title, theme, valid_from, valid_to, version | s1_layer_contract_version (is_current) + s1_theme |
| listLayers / getLayer | invalid_fields | s1_layer_invalid_field |
| registerLayer / updateLayerContract | data_url, style, fields (ورودی)؛ incompatibilities (پاسخ 409) | s1_layer_contract_version, s1_layer_field؛ incompatibilities محاسبه‌شده |
| getMapFeatures | عناصر GeoJSON؛ properties.count (خوشه) | از C1 و data_url لایه‌ها در لحظه درخواست؛ رنگ و نماد از style؛ count محاسبه‌شده |
| getMapFeatures | unavailable_layers, notices | محاسبه‌شده |
| publishContentEvent | result (accepted, ignored) | مقایسه item_version با s1_content_event |
