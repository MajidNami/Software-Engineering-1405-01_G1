# طراحی داده — S6B طراحی مسیر

## تصمیم‌های اصلی

- **PostGIS:** لازم است؛ محدوده پوشش، تقاطع مسیر با محدوده بسته و فاصله تا اقامتگاه پرس‌وجوی مکانی‌اند.
- **DEM:** فایل رستر بیرون از پایگاه داده خوانده می‌شود (برای `FR-12.1`)؛ ارتفاع گره‌ها هنگام ساخت گراف ذخیره می‌شود.
- **نیمرخ‌ها:** فایل پیکربندی نسخه‌دار (`NFR-14.1`)، نه جدول؛ مسیر فقط `profile_version` را نگه می‌دارد. هر مسیر نسخه نیمرخی را که با آن محاسبه شده است در `profile_version` نگه می‌دارد. تغییر نسخه فایل نیمرخ فقط بر محاسبات مسیرهای جدید اثر می‌گذارد و نسخه ثبت‌شده مسیرهای قبلی تغییر نمی‌کند.
- **داده سرویس‌های دیگر:** اقامتگاه‌ها هر بار از `C1` خوانده می‌شوند و فقط `place_id` مرحله ذخیره می‌شود. از اطلاعیه‌های `S4` نسخه محلی نگه می‌داریم تا با قطع `S4` مسیریابی ادامه یابد (`NFR-06.1`). شکل داده `S4` و `C1` پس از انتشار قراردادشان تطبیق داده می‌شود. 
- **رفتار هنگام عدم دسترسی S4:** اگر سرویس S4 در دسترس نباشد یا ارتباط با آن با خطا مواجه شود، سرویس S6B باید بدون متوقف کردن فرایند مسیریابی، از آخرین اطلاعیه‌های دریافت‌شده و ذخیره‌شده در جدول `s6b_closure` استفاده کند. همچنین باید در پاسخ مسیر، هشداری مبنی بر احتمال قدیمی بودن اطلاعات بسته بودن راه‌ها درج شود. پس از برقراری مجدد ارتباط با S4، اطلاعیه‌ها به‌روزرسانی شوند.
- **پشتیبان‌گیری:** `pg_dump` روزانه از جدول‌های کاربر و اطلاعیه؛ نگهداری نسخه‌ها حداکثر ۳۰ روز تا `NFR-08.1` نقض نشود. گراف از منبع دوباره ساخته می‌شود.
- **پاک‌سازی:** کار روزانه، مسیرهای `deleted` قدیمی‌تر از ۳۰ روز و مسیرهای `cancelled` و `ready` قدیمی‌تر از ۲۴ ساعت را با ردیف‌های وابسته پاک می‌کند.

## نمودار ER

```mermaid
erDiagram
    s6b_graph_version ||--o{ s6b_graph_node : "has"
    s6b_graph_version ||--o{ s6b_graph_edge : "has"
    s6b_graph_node ||--o{ s6b_graph_edge : "from"
    s6b_graph_node ||--o{ s6b_graph_edge : "to"
    s6b_graph_version ||--o{ s6b_route : "built on"
    s6b_route ||--o{ s6b_route_waypoint : "has"
    s6b_route ||--o{ s6b_route_segment : "has"
    s6b_route ||--o{ s6b_route_elevation : "has"
    s6b_route ||--o{ s6b_route_warning : "has"
    s6b_route ||--o{ s6b_route_stage : "has"
    s6b_route ||--o{ s6b_route_closure : "has"
    s6b_closure ||--o{ s6b_route_closure : "affects"
    s6b_route ||--o{ s6b_notification : "notifies"
    s6b_route ||--o{ s6b_layer_publication : "publishes"
    s6b_graph_version {
        bigint id PK
        timestamptz osm_snapshot_at
        timestamptz started_at
        timestamptz activated_at
        timestamptz failed_at
        integer edge_count
        geometry coverage_area
    }
    s6b_graph_node {
        bigint id PK
        bigint graph_version_id FK
        bigint osm_node_id
        geometry location
        real elevation_m
    }
    s6b_graph_edge {
        bigint id PK
        bigint graph_version_id FK
        bigint from_node_id FK
        bigint to_node_id FK
        bigint osm_way_id
        geometry geometry
        real length_m
        varchar surface
        smallint technical_grade
    }
    s6b_route {
        uuid id PK
        bigint user_id
        bigint graph_version_id FK
        varchar name
        varchar activity_type
        varchar profile_version
        varchar status
        boolean is_public
        geometry geometry
        real distance_m
        integer duration_s
        real ascent_m
        real descent_m
        varchar difficulty
        integer daily_limit_m
        timestamptz created_at
        timestamptz updated_at
        timestamptz deleted_at
    }
    s6b_route_waypoint {
        bigint id PK
        uuid route_id FK
        smallint seq
        geometry location
    }
    s6b_route_segment {
        bigint id PK
        uuid route_id FK
        integer seq
        bigint osm_way_id
        geometry geometry
        real length_m
        varchar surface
    }
    s6b_route_elevation {
        bigint id PK
        uuid route_id FK
        real distance_m
        real elevation_m
    }
    s6b_route_warning {
        bigint id PK
        uuid route_id FK
        varchar type
        real start_m
        real end_m
    }
    s6b_route_stage {
        bigint id PK
        uuid route_id FK
        smallint seq
        real start_m
        real end_m
        bigint place_id
    }
    s6b_closure {
        bigint id PK
        bigint notice_id
        geometry area
        timestamptz valid_from
        timestamptz valid_until
        timestamptz cancelled_at
        timestamptz received_at
    }
    s6b_route_closure {
        bigint id PK
        uuid route_id FK
        bigint closure_id FK
    }
    s6b_notification {
        bigint id PK
        uuid route_id FK
        text reason
        timestamptz created_at
        timestamptz read_at
    }
    s6b_layer_publication {
        bigint id PK
        uuid route_id FK
        varchar action
        timestamptz created_at
        timestamptz last_attempt_at
        timestamptz delivered_at
    }
```

## توضیح جدول‌ها

### `s6b_graph_version`

هر بار ساخت گراف از داده نقشه و DEM (US-09). گراف فعال آخرین ردیفی است که activated_at دارد.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | کلید اصلی | شناسه ردیف |
| `osm_snapshot_at` | TIMESTAMPTZ | غیرخالی | تاریخ داده OSM |
| `started_at` | TIMESTAMPTZ | غیرخالی | شروع ساخت |
| `activated_at` | TIMESTAMPTZ | اختیاری | زمان جایگزینی |
| `failed_at` | TIMESTAMPTZ | اختیاری | زمان شکست ساخت یا بررسی |
| `edge_count` | INTEGER | اختیاری، ≥ ۰ | تعداد یال‌های نسخه گراف؛ برای بررسی معیار حداقل ۹۰٪ تعداد یال‌های گراف قبلی طبق DE-17 استفاده می‌شود. بررسی یافتن مسیر برای ۵ جفت نقطه مرجع نیز در فرایند بررسی سازگاری گراف انجام می‌شود. |
| `coverage_area` | GEOMETRY(MultiPolygon,4326) | غیرخالی | محدوده پوشش جغرافیایی این نسخه گراف؛ برای بررسی قرارگیری نقاط درخواستی داخل محدوده |

داده نمونه:

| `id` | `osm_snapshot_at` | `started_at` | `activated_at` | `failed_at` | `edge_count` |
| --- | --- | --- | --- | --- | --- |
| 1 | 2026-12-20T00:00+03:30 | 2026-12-21T02:00+03:30 | 2026-12-21T02:40+03:30 | NULL | 48210 |
| 2 | 2026-12-27T00:00+03:30 | 2026-12-28T02:00+03:30 | NULL | 2026-12-28T02:31+03:30 | 30110 |

### `s6b_graph_node`

گره‌های گراف مسیرها.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | کلید اصلی | شناسه ردیف |
| `graph_version_id` | BIGINT | غیرخالی؛ کلید خارجی | نسخه گراف |
| `osm_node_id` | BIGINT | غیرخالی؛ همراه نسخه یکتا | شناسه در OSM |
| `location` | GEOMETRY(Point,4326) | غیرخالی | مختصات |
| `elevation_m` | REAL | اختیاری؛ NULL یعنی نامشخص | ارتفاع از DEM |

داده نمونه:

| `id` | `graph_version_id` | `osm_node_id` | `location` | `elevation_m` |
| --- | --- | --- | --- | --- |
| 10 | 1 | 512001 | POINT(51.412 35.812) | 1720 |
| 11 | 1 | 512002 | POINT(51.413 35.815) | 1788 |

### `s6b_graph_edge`

یال‌های گراف (بخش‌های راه).

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | کلید اصلی | شناسه ردیف |
| `graph_version_id` | BIGINT | غیرخالی؛ کلید خارجی | نسخه گراف |
| `from_node_id` | BIGINT | غیرخالی؛ کلید خارجی | گره ابتدا |
| `to_node_id` | BIGINT | غیرخالی؛ کلید خارجی | گره انتها |
| `osm_way_id` | BIGINT | غیرخالی | شناسه راه در OSM |
| `geometry` | GEOMETRY(LineString,4326) | غیرخالی | شکل یال |
| `length_m` | REAL | غیرخالی، > ۰ | طول |
| `surface` | VARCHAR | غیرخالی؛ asphalt, dirt, rocky, unknown | نوع سطح |
| `technical_grade` | SMALLINT | اختیاری | دشواری فنی |

داده نمونه:

| `id` | `graph_version_id` | `from_node_id` | `to_node_id` | `osm_way_id` | `geometry` | `length_m` | `surface` | `technical_grade` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 100 | 1 | 10 | 11 | 9001 | LINESTRING(…) | 360 | dirt | 2 |
| 101 | 1 | 11 | 12 | 9001 | LINESTRING(…) | 210 | unknown | NULL |

### `s6b_route`

موجودیت اصلی: مسیر طراحی‌شده کاربر. مسیر ناموفق ذخیره نمی‌شود (FR-01.2). عمومی بودن جدا از وضعیت است (FR-13.1).

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | UUID | کلید اصلی | شناسه غیرقابل‌حدس مسیر |
| `user_id` | BIGINT | غیرخالی | شناسه کاربر در هسته؛ بدون کلید خارجی |
| `graph_version_id` | BIGINT | غیرخالی؛ کلید خارجی | گرافی که مسیر روی آن ساخته یا بازبینی شده |
| `name` | VARCHAR | غیرخالی | نام مسیر برای GPX و اعلان |
| `activity_type` | VARCHAR | غیرخالی؛ urban_walking, hiking, road_cycling, mountain_biking | نوع فعالیت |
| `profile_version` | VARCHAR | غیرخالی | نسخه نیمرخ (NFR-14.1) |
| `status` | VARCHAR | غیرخالی؛ ready, saved, cancelled, needs_review, invalid, deleted | حالت‌های مدل حالت |
| `is_public` | BOOLEAN | غیرخالی، پیش‌فرض false | نمایش عمومی |
| `geometry` | GEOMETRY(LineString,4326) | غیرخالی | هندسه مسیر |
| `distance_m` | REAL | غیرخالی، ≥ ۰ | مسافت |
| `duration_s` | INTEGER | غیرخالی، ≥ ۰ | زمان تقریبی |
| `ascent_m` | REAL | غیرخالی، ≥ ۰ | صعود |
| `descent_m` | REAL | غیرخالی، ≥ ۰ | فرود |
| `difficulty` | VARCHAR | غیرخالی؛ easy, medium, hard | دشواری |
| `daily_limit_m` | INTEGER | اختیاری، > ۰ | سقف روزانه (US-05) |
| `created_at` | TIMESTAMPTZ | غیرخالی | زمان ساخت |
| `updated_at` | TIMESTAMPTZ | غیرخالی | آخرین تغییر |
| `deleted_at` | TIMESTAMPTZ | اختیاری | مبنای پاک‌سازی ۳۰ روزه (NFR-08.1) |

داده نمونه:

| `id` | `user_id` | `graph_version_id` | `name` | `activity_type` | `profile_version` | `status` | `is_public` | `geometry` | `distance_m` | `duration_s` | `ascent_m` | `descent_m` | `difficulty` | `daily_limit_m` | `created_at` | `updated_at` | `deleted_at` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 7b1e…01 | 42 | 1 | توچال از دربند | hiking | 1.0.0 | saved | false | LINESTRING(…) | 7400 | 11700 | 920 | 80 | hard | NULL | 2027-01-02T09:00+03:30 | 2027-01-02T09:05+03:30 | NULL |
| 7b1e…02 | 43 | 1 | گشت درکه | hiking | 1.0.0 | invalid | false | LINESTRING(…) | 5100 | 6300 | 260 | 260 | easy | NULL | 2027-01-03T10:00+03:30 | 2027-01-05T07:00+03:30 | NULL |

### `s6b_route_waypoint`

نقاط انتخابی کاربر.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | کلید اصلی | شناسه ردیف |
| `route_id` | UUID | غیرخالی؛ کلید خارجی به s6b_route | مسیر مربوط |
| `seq` | SMALLINT | غیرخالی؛ همراه route_id یکتا |ترتیب نقطه در مسیر؛ مقدار ۰ نقطه شروع، بزرگ‌ترین مقدار نقطه مقصد و مقادیر بین آن‌ها نقاط میانی هستند. حداکثر ۱۲ نقطه مجاز است. |
| `location` | GEOMETRY(Point,4326) | غیرخالی | مختصات |

داده نمونه:

| `id` | `route_id` | `seq` | `location` |
| --- | --- | --- | --- |
| 1 | 7b1e…01 | 0 | POINT(51.425 35.821) |
| 2 | 7b1e…01 | 1 | POINT(51.419 35.884) |

### `s6b_route_segment`

بخش‌های مسیر؛ مستقل از نسخه گراف نگه داشته می‌شود تا تعویض گراف مسیر ذخیره‌شده را خراب نکند.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | کلید اصلی | شناسه ردیف |
| `route_id` | UUID | غیرخالی؛ کلید خارجی به s6b_route | مسیر مربوط |
| `seq` | INTEGER | غیرخالی؛ همراه route_id یکتا | ترتیب |
| `osm_way_id` | BIGINT | غیرخالی | برای تشخیص تغییر راه |
| `geometry` | GEOMETRY(LineString,4326) | غیرخالی | شکل بخش |
| `length_m` | REAL | غیرخالی، > ۰ | طول |
| `surface` | VARCHAR | غیرخالی؛ asphalt, dirt, rocky, unknown | منبع سهم سطح |

داده نمونه:

| `id` | `route_id` | `seq` | `osm_way_id` | `geometry` | `length_m` | `surface` |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 7b1e…01 | 1 | 9001 | LINESTRING(…) | 360 | dirt |
| 2 | 7b1e…01 | 2 | 9001 | LINESTRING(…) | 210 | unknown |

### `s6b_route_elevation`

نقاط نمودار ارتفاع هموارشده.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | کلید اصلی | شناسه ردیف |
| `route_id` | UUID | غیرخالی؛ کلید خارجی به s6b_route | مسیر مربوط |
| `distance_m` | REAL | غیرخالی؛ همراه route_id یکتا | فاصله از شروع |
| `elevation_m` | REAL | اختیاری؛ NULL یعنی نامشخص | ارتفاع |

داده نمونه:

| `id` | `route_id` | `distance_m` | `elevation_m` |
| --- | --- | --- | --- |
| 1 | 7b1e…01 | 0 | 1720 |
| 2 | 7b1e…01 | 100 | 1742 |

### `s6b_route_warning`

هشدارهای شیب تند و سطح نامشخص (FR-03.3 و FR-03.4).

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | کلید اصلی | شناسه ردیف |
| `route_id` | UUID | غیرخالی؛ کلید خارجی به s6b_route | مسیر مربوط |
| `type` | VARCHAR | غیرخالی؛ steep, unknown_surface | نوع هشدار |
| `start_m` | REAL | غیرخالی، ≥ ۰ | ابتدا |
| `end_m` | REAL | غیرخالی، > start_m | انتها |

داده نمونه:

| `id` | `route_id` | `type` | `start_m` | `end_m` |
| --- | --- | --- | --- | --- |
| 1 | 7b1e…01 | steep | 1200 | 1330 |
| 2 | 7b1e…01 | unknown_surface | 360 | 570 |

### `s6b_route_stage`

مرحله‌های مسیر چندروزه؛ از اقامتگاه فقط شناسه C1.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | کلید اصلی | شناسه ردیف |
| `route_id` | UUID | غیرخالی؛ کلید خارجی به s6b_route | مسیر مربوط |
| `seq` | SMALLINT | غیرخالی؛ همراه route_id یکتا | شماره روز |
| `start_m` | REAL | غیرخالی | ابتدا |
| `end_m` | REAL | غیرخالی، > start_m | انتها |
| `place_id` | BIGINT | اختیاری | اقامتگاه در C1؛ NULL یعنی بدون اقامتگاه نزدیک |

داده نمونه:

| `id` | `route_id` | `seq` | `start_m` | `end_m` | `place_id` |
| --- | --- | --- | --- | --- | --- |
| 1 | 7b1e…03 | 1 | 0 | 14200 | 4821 |
| 2 | 7b1e…03 | 2 | 14200 | 27900 | NULL |

### `s6b_closure`

نسخه محلی اطلاعیه‌های بسته شدن S4 (N-02 و N-04).

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | کلید اصلی | شناسه ردیف |
| `notice_id` | BIGINT | غیرخالی، یکتا | شناسه اطلاعیه در S4 |
| `area` | GEOMETRY(Polygon,4326) | غیرخالی | محدوده بسته |
| `valid_from` | TIMESTAMPTZ | غیرخالی | شروع |
| `valid_until` | TIMESTAMPTZ | غیرخالی | پایان |
| `cancelled_at` | TIMESTAMPTZ | اختیاری | لغو زودهنگام |
| `received_at` | TIMESTAMPTZ | غیرخالی | زمان دریافت (NFR-06.1) |

داده نمونه:

| `id` | `notice_id` | `area` | `valid_from` | `valid_until` | `cancelled_at` | `received_at` |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 301 | POLYGON(…) | 2027-01-04T00:00+03:30 | 2027-01-10T00:00+03:30 | NULL | 2027-01-03T18:00+03:30 |
| 2 | 302 | POLYGON(…) | 2027-01-05T00:00+03:30 | 2027-01-08T00:00+03:30 | 2027-01-06T09:00+03:30 | 2027-01-04T20:00+03:30 |

### `s6b_route_closure`

اینکه کدام اطلاعیه روی کدام مسیر اثر گذاشته است (FR-08.6).

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | کلید اصلی | شناسه ردیف |
| `route_id` | UUID | غیرخالی؛ کلید خارجی به s6b_route | مسیر مربوط |
| `closure_id` | BIGINT | غیرخالی؛ کلید خارجی؛ همراه route_id یکتا | اطلاعیه |

داده نمونه:

| `id` | `route_id` | `closure_id` |
| --- | --- | --- |
| 1 | 7b1e…02 | 1 |
| 2 | 7b1e…02 | 2 |

### `s6b_notification`

اعلان به صاحب مسیر (FR-08.5)؛ گیرنده از s6b_route به دست می‌آید.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | کلید اصلی | شناسه ردیف |
| `route_id` | UUID | غیرخالی؛ کلید خارجی به s6b_route | مسیر مربوط |
| `reason` | TEXT | غیرخالی | علت |
| `created_at` | TIMESTAMPTZ | غیرخالی | زمان |
| `read_at` | TIMESTAMPTZ | اختیاری | زمان خواندن |

داده نمونه:

| `id` | `route_id` | `reason` | `created_at` | `read_at` |
| --- | --- | --- | --- | --- |
| 1 | 7b1e…02 | بخشی از مسیر به علت برف بسته است | 2027-01-05T07:00+03:30 | NULL |
| 2 | 7b1e…01 | مسیر در گراف جدید تغییر کرده است | 2027-01-06T08:00+03:30 | 2027-01-06T09:00+03:30 |

### `s6b_layer_publication`

پیگیری ارسال تغییر لایه عمومی به S1 و تکرار آن (FR-13.2 تا FR-13.4).

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | کلید اصلی | شناسه ردیف |
| `route_id` | UUID | غیرخالی؛ کلید خارجی به s6b_route | مسیر مربوط |
| `action` | VARCHAR | غیرخالی؛ published, removed | نوع تغییر |
| `created_at` | TIMESTAMPTZ | غیرخالی | شروع مهلت ۲۴ ساعته |
| `last_attempt_at` | TIMESTAMPTZ | اختیاری | آخرین تلاش |
| `delivered_at` | TIMESTAMPTZ | اختیاری | زمان تحویل |

داده نمونه:

| `id` | `route_id` | `action` | `created_at` | `last_attempt_at` | `delivered_at` |
| --- | --- | --- | --- | --- | --- |
| 1 | 7b1e…01 | published | 2027-01-02T09:05+03:30 | 2027-01-02T09:05+03:30 | 2027-01-02T09:05+03:30 |
| 2 | 7b1e…02 | removed | 2027-01-05T07:00+03:30 | 2027-01-05T07:10+03:30 | NULL |

## قرارداد و داده

منبع هر فیلد پاسخ‌های قرارداد `0.1.0`:

| عملیات | فیلد | منبع |
| --- | --- | --- |
| getRoute | id, name, activity_type, status, profile_version, updated_at | ستون‌های هم‌نام `s6b_route` |
| getRoute | visibility | `s6b_route.is_public` |
| getRoute | geometry, distance_m, duration_s, ascent_m, descent_m, difficulty | ستون‌های هم‌نام `s6b_route` |
| getElevations | elevations_m | فایل DEM (بیرون از پایگاه داده) |
| listPublicRoutes | count, next, previous | محاسبه صفحه‌بندی |
| listPublicRoutes | results | `s6b_route` با `is_public = true` و `status = saved` |
| webhook publicRouteChanged | route_id, action | `s6b_layer_publication` |
| webhook publicRouteChanged | route | `s6b_route` |
| webhook routeStatusChanged | route_id, status, updated_at | `s6b_route` |
| webhook routeStatusChanged | reason | `s6b_notification.reason` |
