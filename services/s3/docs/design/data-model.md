# طراحی داده — سرویس S3 (رویدادها و تجربه‌ها)

## تصمیم‌های اصلی

- **امکانات PostgreSQL:** به PostGIS نیازی نیست. مختصات متعلق به C1 است و تطبیق مکانی با `place_id` و `city_id` انجام می‌شود. از partial unique index، ‏`JSONB` (بدنه رخداد) و قفل `SELECT … FOR UPDATE` استفاده می‌شود.
- **داده سرویس‌های دیگر:** نام و مختصات مکان (C1)، میراث (S7) و امتیاز برگزارکننده (S5) هنگام درخواست خوانده می‌شوند و فقط کش کوتاه‌مدت در حافظه دارند. سابقه پیمایش (S4) هرگز ذخیره نمی‌شود.
- **دو استثنا:** `city_id` هر مکان نگه داشته می‌شود تا جستجوی منطقه‌ای هنگام قطعی C1 هم کار کند. دسته، شدت و بازه اطلاعیه‌های S4 کپی می‌شوند، چون S4 آن‌ها را ارسال می‌کند و نشان «نیازمند توجه» به آن‌ها وابسته است.
- **ظرفیت:** شمارنده ذخیره نمی‌شود و ثبت‌نام‌های `pending_hold` و `confirmed` زیر قفل ردیف جلسه شمرده می‌شوند (FR-07.1). جزئیات در «کنترل ظرفیت و رزرو گروهی».
- **رخدادها:** تغییر داده و ردیف outbox در یک تراکنش ثبت می‌شوند (NFR-13.1).
- **نگهداری:** ۱۲ ماه پس از پایان جلسه، شناسه کاربر در ثبت‌نام، گروه و سنجش شرط NULL می‌شود (NFR-06.3).
- **پشتیبان‌گیری:** نسخه کامل روزانه و آرشیو پیوسته WAL برای بازیابی تا لحظه مشخص؛ نگهداری ۱۴ روزه و آزمون ماهانه بازیابی. پس از هر بازیابی، ناشناس‌سازی دوباره اجرا می‌شود.
- **فرض منطقه:** «منطقه» در جستجو معادل شهر C1 است.

## کنترل ظرفیت و رزرو گروهی

هر عملیاتی که صندلی‌ها یا صف را تغییر می‌دهد (رزرو، تأیید، لغو، انقضا، پیشنهاد صف، تغییر ظرفیت و لغو جلسه) در یک تراکنش انجام می‌شود و اول ردیف `s3_session` را با `SELECT … FOR UPDATE` قفل می‌کند.

- **رزرو:** جلسه باید `published`، آغازنشده و دارای `capacity` باشد و تعداد صندلی‌های مصرف‌شده به علاوه‌ی درخواست از `capacity` بیشتر نشود (FR-06.5، FR-07.1).
- **تأیید:** فقط برای `pending_hold` با `hold_expires_at` نگذشته، حتی اگر کار انقضا هنوز اجرا نشده باشد (FR-06.2). کار انقضا هنگام راه‌اندازی سرویس هم اجرا می‌شود (NFR-06.2).
- **صف:** در همان تراکنشی که صندلی آزاد می‌شود، تا وقتی صندلی آزاد و فرد منتظر هست، به ترتیب `waitlisted_at` رزرو ۳۰ دقیقه‌ای ساخته می‌شود تا درخواست تازه از صف جلو نزند (FR-09.2). پس از آغاز جلسه پیشنهادی ساخته نمی‌شود.
- **تغییر ظرفیت:** مقدار جدید از تعداد صندلی‌های مصرف‌شده کمتر نمی‌شود (FR-07.3).
- **گروه:** ۲ تا ۱۰ نفر شامل سرگروه. همه‌ی اعضا در یک تراکنش، برای یک جلسه و با یک `hold_expires_at` ثبت می‌شوند؛ اگر یک عضو نامعتبر باشد یا ظرفیت کم باشد، هیچ ردیفی ساخته نمی‌شود (FR-08.1، FR-08.2).
- **تأیید و لغو گروه:** فقط سرگروه رزرو گروه را تأیید یا کل گروه را لغو می‌کند و تغییر روی همه‌ی اعضا هم‌زمان است (FR-08.3، FR-08.4). انقضا هم برای کل گروه است (FR-06.3).
- **گروه و صف:** عضو گروه وارد صف نمی‌شود (DE-04)؛ قید CHECK هم آن را تضمین می‌کند.
- **باز:** SRS لغو انفرادی یک عضو پس از قطعی شدن را صریح تعیین نکرده است. رضایت هر عضو برای بررسی شرط هم باز است (OQ-07).

## نمودار ER

```mermaid
erDiagram
    s3_event ||--o| s3_recurrence_rule : repeats_by
    s3_place ||--o{ s3_recurrence_rule : default_place
    s3_recurrence_rule ||--o{ s3_recurrence_weekday : on_days
    s3_event ||--o{ s3_session : occurs_as
    s3_place ||--o{ s3_session : hosts
    s3_session ||--o{ s3_registration : has
    s3_registration_group |o--o{ s3_registration : includes
    s3_session ||--o{ s3_eligibility_check : checked_for
    s3_registration ||--o| s3_review_permit : earns
    s3_phenomenon ||--o{ s3_phenomenon_season : has
    s3_phenomenon_season ||--o{ s3_observation_report : supported_by
    s3_session ||--o{ s3_session_notice : affected_by
    s3_notice ||--o{ s3_session_notice : linked_in
    s3_outbox_event ||--o{ s3_outbox_delivery : delivered_to
    s3_volunteer_slot ||--o| s3_companion_match : matched_in
    s3_organizer_request {
        bigint id PK
        bigint user_id UK
        varchar name
        varchar activity_type
        text activity_description
        varchar status
        text rejection_reason
        bigint decided_by
        timestamptz decided_at
        timestamptz created_at
    }
    s3_place {
        bigint id PK
        bigint city_id
    }
    s3_event {
        bigint id PK
        varchar kind
        varchar category
        varchar title
        text description
        bigint organizer_user_id
        bigint heritage_element_id
        int version
        timestamptz created_at
        timestamptz updated_at
    }
    s3_recurrence_rule {
        bigint id PK
        bigint event_id FK, UK
        bigint place_id FK
        varchar frequency
        smallint month
        smallint day
        date once_on
        time start_time
        int duration_minutes
    }
    s3_recurrence_weekday {
        bigint rule_id PK, FK
        smallint weekday PK
    }
    s3_session {
        bigint id PK
        bigint event_id FK
        bigint place_id FK
        timestamptz starts_at
        timestamptz ends_at
        varchar status
        smallint capacity
        smallint min_completed_trails
        text cancel_reason
        int version
    }
    s3_registration_group {
        bigint id PK
        bigint leader_user_id
        timestamptz created_at
    }
    s3_registration {
        bigint id PK
        bigint session_id FK
        bigint group_id FK
        bigint user_id
        varchar status
        varchar status_before_cancel
        timestamptz hold_expires_at
        timestamptz waitlisted_at
        timestamptz schedule_changed_at
        timestamptz created_at
        timestamptz updated_at
    }
    s3_eligibility_check {
        bigint id PK
        bigint session_id FK
        bigint user_id
        timestamptz consented_at
        varchar result
        timestamptz checked_at
    }
    s3_review_permit {
        bigint id PK
        bigint registration_id FK, UK
        varchar audience
        timestamptz issued_at
        timestamptz expires_at
        text token
    }
    s3_phenomenon {
        bigint id PK
        varchar name
        bigint city_id
        smallint typical_duration_days
        timestamptz created_at
    }
    s3_phenomenon_season {
        bigint id PK
        bigint phenomenon_id FK
        smallint season_year
        varchar status
        date window_start
        date window_end
        date actual_start
        int version
        timestamptz updated_at
    }
    s3_observation_report {
        bigint id PK
        bigint season_id FK
        bigint user_id
        date observed_on
        timestamptz created_at
    }
    s3_notice {
        bigint id PK
        varchar category
        varchar severity
        timestamptz valid_from
        timestamptz valid_to
        timestamptz updated_at
    }
    s3_session_notice {
        bigint session_id PK, FK
        bigint notice_id PK, FK
    }
    s3_outbox_event {
        uuid id PK
        varchar event_type
        varchar entity_type
        bigint entity_id
        int entity_version
        jsonb payload
        timestamptz created_at
    }
    s3_outbox_delivery {
        uuid event_id PK, FK
        varchar target PK
        int attempts
        timestamptz next_attempt_at
        timestamptz delivered_at
    }
    s3_volunteer_slot {
        bigint id PK
        bigint user_id
        bigint city_id
        date available_on
    }
    s3_companion_match {
        bigint id PK
        bigint slot_id FK, UK
        bigint traveler_user_id
        timestamptz created_at
    }
```

## توضیح جدول‌ها

### s3_organizer_request

درخواست و وضعیت نقش برگزارکننده؛ برای هر کاربر یک ردیف که پس از رد، دوباره به انتظار برمی‌گردد.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | PK | شناسه ردیف |
| `user_id` | BIGINT | NOT NULL, UNIQUE | کاربر (هسته سامانه) |
| `name` | VARCHAR(150) | NOT NULL | نام فرد یا باشگاه |
| `activity_type` | VARCHAR(20) | NOT NULL: individual, club | نوع فعالیت |
| `activity_description` | TEXT | NOT NULL | توضیح فعالیت |
| `status` | VARCHAR(20) | NOT NULL: pending, approved, rejected | وضعیت نقش |
| `rejection_reason` | TEXT | اجباری وقتی rejected | دلیل رد |
| `decided_by` | BIGINT | — | مدیر تصمیم‌گیرنده (هسته) |
| `decided_at` | TIMESTAMPTZ | — | زمان تصمیم |
| `created_at` | TIMESTAMPTZ | NOT NULL | زمان آخرین ارسال درخواست |

داده نمونه:

| id | user_id | name | activity_type | activity_description | status | rejection_reason | decided_by | decided_at | created_at |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 101 | خانه بوم‌گردی نیاسر | individual | نان‌پزی سنتی | approved | NULL | 9 | 2027-04-01T10:00+03:30 | 2027-03-28T09:00+03:30 |
| 2 | 102 | باشگاه کوه‌نوردی کاشان | club | کوه‌پیمایی | approved | NULL | 9 | 2027-04-04T10:00+03:30 | 2027-04-03T12:00+03:30 |
| 3 | 103 | مینا رضایی | individual | کارگاه سفال | pending | NULL | NULL | NULL | 2027-04-06T12:00+03:30 |

### s3_place

نگاشت شناسه مکان C1 به شناسه شهر، برای جستجوی منطقه‌ای. نام، نشانی و مختصات ذخیره نمی‌شود.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | PK | همان شناسه مکان در C1 |
| `city_id` | BIGINT | NOT NULL | شناسه شهر در C1 |

داده نمونه:

| id | city_id |
| --- | --- |
| 4821 | 1043 |
| 4907 | 1043 |

### s3_event

تعریف رویداد تقویمی یا تجربه گروهی (بدون زمان برگزاری).

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | PK | شناسه ردیف |
| `kind` | VARCHAR(20) | NOT NULL: festival, cultural, seasonal, experience | نوع رویداد |
| `category` | VARCHAR(30) | NOT NULL: culture, nature, food, craft | دسته؛ nature همان طبیعت‌گردی |
| `title` | VARCHAR(200) | NOT NULL | عنوان |
| `description` | TEXT | NOT NULL | شرح |
| `organizer_user_id` | BIGINT | برای experience اجباری | برگزارکننده (هسته) |
| `heritage_element_id` | BIGINT | — | عنصر میراث ناملموس در S7 |
| `version` | INT | NOT NULL, DEFAULT 1 | نسخه برای رخدادهای تغییر |
| `created_at` | TIMESTAMPTZ | NOT NULL | زمان ثبت |
| `updated_at` | TIMESTAMPTZ | NOT NULL | آخرین ویرایش |

داده نمونه:

| id | kind | category | title | description | organizer_user_id | heritage_element_id | version | created_at | updated_at |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 10 | festival | culture | جشن گلاب‌گیری | آیین گلاب‌گیری کاشان | NULL | 33 | 1 | 2027-03-01T09:00+03:30 | 2027-03-01T09:00+03:30 |
| 11 | experience | food | نان‌پزی با خانواده روستایی | پخت نان محلی | 101 | NULL | 2 | 2027-04-02T09:00+03:30 | 2027-04-05T09:00+03:30 |
| 12 | cultural | craft | بازار هفتگی صنایع‌دستی | عرضه دست‌بافته‌ها | NULL | NULL | 1 | 2027-03-02T09:00+03:30 | 2027-03-02T09:00+03:30 |
| 13 | experience | nature | کوه‌پیمایی باشگاه | پیمایش یک‌روزه | 102 | NULL | 1 | 2027-04-08T09:00+03:30 | 2027-04-08T09:00+03:30 |

### s3_recurrence_rule

قاعده تکرار رویداد تقویمی؛ وقوع‌ها از روی آن ساخته می‌شوند.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | PK | شناسه ردیف |
| `event_id` | BIGINT | NOT NULL, UNIQUE, FK s3_event | رویداد |
| `place_id` | BIGINT | NOT NULL, FK s3_place | مکان پیش‌فرض وقوع‌ها |
| `frequency` | VARCHAR(20) | NOT NULL: yearly_jalali, yearly_gregorian, weekly, once | نوع تکرار |
| `month` | SMALLINT | فقط سالانه، 1 تا 12 | ماه |
| `day` | SMALLINT | فقط سالانه، 1 تا 31 | روز |
| `once_on` | DATE | فقط once | تاریخ برگزاری |
| `start_time` | TIME | NOT NULL | ساعت آغاز (Asia/Tehran) |
| `duration_minutes` | INT | NOT NULL, > 0 | مدت هر وقوع |

داده نمونه:

| id | event_id | place_id | frequency | month | day | once_on | start_time | duration_minutes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 10 | 4907 | yearly_jalali | 2 | 10 | NULL | 08:00 | 600 |
| 2 | 12 | 4821 | weekly | NULL | NULL | NULL | 17:00 | 120 |

### s3_recurrence_weekday

روزهای هفته برای قاعده هفتگی.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `rule_id` | BIGINT | PK, FK s3_recurrence_rule | قاعده |
| `weekday` | SMALLINT | PK, 0 تا 6 (0 = شنبه) | روز هفته |

داده نمونه:

| rule_id | weekday |
| --- | --- |
| 2 | 5 |
| 2 | 6 |

### s3_session

جلسه (وقوع) یک رویداد؛ ظرفیت و ثبت‌نام به آن تعلق دارد.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | PK | شناسه ردیف |
| `event_id` | BIGINT | NOT NULL, FK s3_event | رویداد |
| `place_id` | BIGINT | NOT NULL, FK s3_place | مکان |
| `starts_at` | TIMESTAMPTZ | NOT NULL | آغاز |
| `ends_at` | TIMESTAMPTZ | NOT NULL, > starts_at | پایان |
| `status` | VARCHAR(20) | NOT NULL: draft, published, cancelling, cancelled, held | وضعیت جلسه |
| `capacity` | SMALLINT | NULL یا 1 تا 100 | NULL یعنی بدون ثبت‌نام |
| `min_completed_trails` | SMALLINT | NULL یا > 0 | شرط شرکت |
| `cancel_reason` | TEXT | اجباری در cancelling و cancelled | دلیل لغو |
| `version` | INT | NOT NULL, DEFAULT 1 | نسخه برای رخدادها |

داده نمونه:

| id | event_id | place_id | starts_at | ends_at | status | capacity | min_completed_trails | cancel_reason | version |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 500 | 10 | 4907 | 2027-04-30T08:00+03:30 | 2027-04-30T18:00+03:30 | published | NULL | NULL | NULL | 1 |
| 501 | 11 | 4821 | 2027-05-01T09:00+03:30 | 2027-05-01T12:00+03:30 | held | 8 | NULL | NULL | 2 |
| 502 | 13 | 4821 | 2027-05-06T06:00+03:30 | 2027-05-06T14:00+03:30 | published | 2 | 2 | NULL | 1 |

### s3_registration_group

درخواست ثبت‌نام گروهی. جلسه از ردیف‌های ثبت‌نام اعضا به دست می‌آید و یکی بودن آن را تراکنش ساخت گروه تضمین می‌کند.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | PK | شناسه ردیف |
| `leader_user_id` | BIGINT | پس از ناشناس‌سازی NULL | سرگروه (هسته) |
| `created_at` | TIMESTAMPTZ | NOT NULL | زمان درخواست |

داده نمونه:

| id | leader_user_id | created_at |
| --- | --- | --- |
| 70 | 201 | 2027-04-20T10:00+03:30 |
| 71 | 203 | 2027-04-22T09:05+03:30 |

### s3_registration

ثبت‌نام هر نفر در یک جلسه، شامل رزرو موقت و فهرست انتظار.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | PK | شناسه ردیف |
| `session_id` | BIGINT | NOT NULL, FK s3_session | جلسه |
| `group_id` | BIGINT | FK s3_registration_group | گروه، اگر گروهی باشد |
| `user_id` | BIGINT | پس از ناشناس‌سازی NULL | مسافر (هسته) |
| `status` | VARCHAR(25) | NOT NULL: waitlisted, pending_hold, confirmed, expired, cancelled, cancelled_by_session, attended, absent | وضعیت ثبت‌نام |
| `status_before_cancel` | VARCHAR(25) | waitlisted, pending_hold, confirmed؛ اجباری فقط در cancelled_by_session | برای جبران شکست لغو |
| `hold_expires_at` | TIMESTAMPTZ | اجباری در pending_hold | مهلت رزرو |
| `waitlisted_at` | TIMESTAMPTZ | اجباری در waitlisted | ترتیب صف |
| `schedule_changed_at` | TIMESTAMPTZ | — | نشان «زمان یا مکان تغییر کرده» |
| `created_at` | TIMESTAMPTZ | NOT NULL | زمان ثبت |
| `updated_at` | TIMESTAMPTZ | NOT NULL | آخرین تغییر |

داده نمونه:

| id | session_id | group_id | user_id | status | status_before_cancel | hold_expires_at | waitlisted_at | schedule_changed_at | created_at | updated_at |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 900 | 501 | 70 | 201 | attended | NULL | 2027-04-20T10:10+03:30 | NULL | 2027-04-25T10:00+03:30 | 2027-04-20T10:00+03:30 | 2027-05-01T13:00+03:30 |
| 901 | 501 | 70 | 202 | attended | NULL | 2027-04-20T10:10+03:30 | NULL | 2027-04-25T10:00+03:30 | 2027-04-20T10:00+03:30 | 2027-05-01T13:00+03:30 |
| 902 | 502 | 71 | 203 | confirmed | NULL | 2027-04-22T09:15+03:30 | NULL | NULL | 2027-04-22T09:05+03:30 | 2027-04-22T09:08+03:30 |
| 903 | 502 | 71 | 305 | confirmed | NULL | 2027-04-22T09:15+03:30 | NULL | NULL | 2027-04-22T09:05+03:30 | 2027-04-22T09:08+03:30 |
| 904 | 502 | NULL | 206 | waitlisted | NULL | NULL | 2027-04-22T10:00+03:30 | NULL | 2027-04-22T10:00+03:30 | 2027-04-22T10:00+03:30 |

### s3_eligibility_check

رضایت کاربر و نتیجه سنجش شرط. سابقه خام پیمایش ذخیره نمی‌شود.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | PK | شناسه ردیف |
| `session_id` | BIGINT | NOT NULL, FK s3_session | جلسه دارای شرط |
| `user_id` | BIGINT | پس از ناشناس‌سازی NULL | کاربر |
| `consented_at` | TIMESTAMPTZ | NOT NULL | زمان رضایت |
| `result` | VARCHAR(10) | met, not_met؛ NULL اگر S4 پاسخ ندهد | نتیجه |
| `checked_at` | TIMESTAMPTZ | — | زمان سنجش |

داده نمونه:

| id | session_id | user_id | consented_at | result | checked_at |
| --- | --- | --- | --- | --- | --- |
| 1 | 502 | 203 | 2027-04-22T09:00+03:30 | met | 2027-04-22T09:00+03:30 |
| 2 | 502 | 204 | 2027-04-22T09:30+03:30 | not_met | 2027-04-22T09:30+03:30 |
| 3 | 502 | 305 | 2027-04-22T09:02+03:30 | met | 2027-04-22T09:02+03:30 |
| 4 | 502 | 206 | 2027-04-22T09:55+03:30 | met | 2027-04-22T09:55+03:30 |

### s3_review_permit

مجوز نظر امضاشده؛ حداکثر یکی برای هر ثبت‌نام. ردیف در اولین فراخوانی `getMyReviewPermit` برای ثبت‌نام `attended` ساخته می‌شود و `audience` در همان فراخوانی ثابت می‌شود.

**درخواست تکراری:** متن کامل JWT که بار اول امضا شده در `token` ذخیره می‌شود و بدون امضای دوباره برگردانده می‌شود. پس `kid` در header و همه‌ی claimها همان قبلی می‌مانند، حتی پس از تعویض کلید. دو درخواست اول هم‌زمان با `UNIQUE (registration_id)` و `INSERT … ON CONFLICT DO NOTHING` و سپس خواندن ردیف، یک مجوز می‌گیرند. `audience` دیگر پاسخ 409 و مجوز منقضی پاسخ 410 دارد. هنگام ناشناس‌سازی، ردیف مجوز حذف می‌شود چون `token` شناسه‌ی کاربر را دارد.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | PK | شناسه ردیف |
| `registration_id` | BIGINT | NOT NULL, UNIQUE, FK s3_registration | ثبت‌نام حاضر |
| `audience` | VARCHAR(3) | NOT NULL: s5a, s5b | سرویس گیرنده‌ی مجوز |
| `issued_at` | TIMESTAMPTZ | NOT NULL | صدور |
| `expires_at` | TIMESTAMPTZ | NOT NULL، صدور + 60 روز | انقضا |
| `token` | TEXT | NOT NULL | JWT کامل امضاشده (Ed25519) همراه `kid` |

داده نمونه:

| id | registration_id | audience | issued_at | expires_at | token |
| --- | --- | --- | --- | --- | --- |
| 1 | 900 | s5a | 2027-05-01T13:00+03:30 | 2027-06-30T13:00+03:30 | <signed-review-permit> |
| 2 | 901 | s5a | 2027-05-01T13:00+03:30 | 2027-06-30T13:00+03:30 | <signed-review-permit> |

### s3_phenomenon

پدیده طبیعی در یک شهر.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | PK | شناسه ردیف |
| `name` | VARCHAR(150) | NOT NULL | نام پدیده |
| `city_id` | BIGINT | NOT NULL، UNIQUE همراه name | شهر در C1 |
| `typical_duration_days` | SMALLINT | NOT NULL, > 0 | مدت معمول |
| `created_at` | TIMESTAMPTZ | NOT NULL | زمان ثبت |

داده نمونه:

| id | name | city_id | typical_duration_days | created_at |
| --- | --- | --- | --- | --- |
| 1 | شکوفه گل محمدی | 1043 | 20 | 2027-01-10T09:00+03:30 |
| 2 | برگ‌ریزان | 1043 | 25 | 2027-01-10T09:05+03:30 |

### s3_phenomenon_season

وضعیت و بازه تاریخ پدیده در هر سال. ردیف‌های archived سابقه سال‌های گذشته‌اند.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | PK | شناسه ردیف |
| `phenomenon_id` | BIGINT | NOT NULL, FK s3_phenomenon | پدیده |
| `season_year` | SMALLINT | NOT NULL، UNIQUE همراه phenomenon_id | سال شمسی |
| `status` | VARCHAR(15) | NOT NULL: no_estimate, predicted, confirmed, archived | وضعیت تاریخ |
| `window_start` | DATE | NULL فقط در no_estimate و سابقه دستی | آغاز بازه |
| `window_end` | DATE | >= window_start | پایان بازه آغاز |
| `actual_start` | DATE | سابقه دستی یا پس از بایگانی | تاریخ واقعی آغاز |
| `version` | INT | NOT NULL, DEFAULT 1 | نسخه برای رخداد |
| `updated_at` | TIMESTAMPTZ | NOT NULL | آخرین برآورد |

داده نمونه:

| id | phenomenon_id | season_year | status | window_start | window_end | actual_start | version | updated_at |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 20 | 1 | 1405 | archived | 2026-04-28 | 2026-05-03 | 2026-04-30 | 3 | 2026-05-25T00:00+03:30 |
| 21 | 1 | 1406 | predicted | 2027-04-27 | 2027-05-04 | NULL | 1 | 2027-03-01T00:00+03:30 |

### s3_observation_report

گزارش مشاهده شروع پدیده.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | PK | شناسه ردیف |
| `season_id` | BIGINT | NOT NULL, FK s3_phenomenon_season | فصل پدیده |
| `user_id` | BIGINT | NOT NULL | گزارش‌دهنده (هسته) |
| `observed_on` | DATE | NOT NULL، نه در آینده | تاریخ مشاهده |
| `created_at` | TIMESTAMPTZ | NOT NULL | زمان گزارش |

داده نمونه:

| id | season_id | user_id | observed_on | created_at |
| --- | --- | --- | --- | --- |
| 1 | 21 | 201 | 2027-04-29 | 2027-04-29T18:00+03:30 |
| 2 | 21 | 305 | 2027-04-30 | 2027-04-30T08:00+03:30 |

### s3_notice

اطلاعیه‌های دریافتی از S4 که با جلسه‌ای همپوشانی دارند (کپی).

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | PK | همان شناسه اطلاعیه در S4 |
| `category` | VARCHAR(30) | NOT NULL | دسته |
| `severity` | VARCHAR(10) | NOT NULL | شدت؛ مقادیر طبق قرارداد S4 |
| `valid_from` | TIMESTAMPTZ | NOT NULL | آغاز اعتبار |
| `valid_to` | TIMESTAMPTZ | >= valid_from | پایان اعتبار |
| `updated_at` | TIMESTAMPTZ | NOT NULL | آخرین دریافت |

داده نمونه:

| id | category | severity | valid_from | valid_to | updated_at |
| --- | --- | --- | --- | --- | --- |
| 3001 | weather | high | 2027-05-06T00:00+03:30 | 2027-05-07T00:00+03:30 | 2027-05-05T10:00+03:30 |
| 3002 | road | low | 2027-04-30T00:00+03:30 | 2027-05-02T00:00+03:30 | 2027-04-29T10:00+03:30 |

### s3_session_notice

پیوند اطلاعیه با جلسه.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `session_id` | BIGINT | PK, FK s3_session | جلسه |
| `notice_id` | BIGINT | PK, FK s3_notice | اطلاعیه |

داده نمونه:

| session_id | notice_id |
| --- | --- |
| 502 | 3001 |
| 501 | 3002 |

### s3_outbox_event

رخدادهای در انتظار ارسال؛ در همان تراکنش تغییر داده ثبت می‌شوند.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | UUID | PK | شناسه یکتای رخداد |
| `event_type` | VARCHAR(40) | NOT NULL | مانند session.cancelled |
| `entity_type` | VARCHAR(20) | NOT NULL: event, session, season | نوع موجودیت |
| `entity_id` | BIGINT | NOT NULL | شناسه موجودیت |
| `entity_version` | INT | NOT NULL | نسخه موجودیت |
| `payload` | JSONB | NOT NULL | بدنه رخداد |
| `created_at` | TIMESTAMPTZ | NOT NULL | زمان ثبت |

داده نمونه:

| id | event_type | entity_type | entity_id | entity_version | payload | created_at |
| --- | --- | --- | --- | --- | --- | --- |
| 6f1c…a1 | session.rescheduled | session | 501 | 2 | {"old":"…","new":"…"} | 2027-04-25T10:00+03:30 |
| 9b2e…c4 | phenomenon.date_changed | season | 21 | 1 | {"status":"predicted"} | 2027-03-01T00:00+03:30 |

### s3_outbox_delivery

وضعیت تحویل هر رخداد به هر سرویس.

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `event_id` | UUID | PK, FK s3_outbox_event | رخداد |
| `target` | VARCHAR(5) | PK: S1, S2, S4, S5A, S5B | سرویس گیرنده |
| `attempts` | INT | NOT NULL, DEFAULT 0 | تعداد تلاش |
| `next_attempt_at` | TIMESTAMPTZ | — | تلاش بعدی |
| `delivered_at` | TIMESTAMPTZ | — | زمان تحویل |

داده نمونه:

| event_id | target | attempts | next_attempt_at | delivered_at |
| --- | --- | --- | --- | --- |
| 6f1c…a1 | S2 | 1 | NULL | 2027-04-25T10:00+03:30 |
| 6f1c…a1 | S4 | 2 | 2027-04-25T10:10+03:30 | NULL |

### s3_volunteer_slot

بازه آزاد میزبان داوطلب (US-10، اختیاری).

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | PK | شناسه ردیف |
| `user_id` | BIGINT | NOT NULL | میزبان داوطلب |
| `city_id` | BIGINT | NOT NULL | شهر در C1 |
| `available_on` | DATE | NOT NULL، UNIQUE همراه user_id | روز آزاد |

داده نمونه:

| id | user_id | city_id | available_on |
| --- | --- | --- | --- |
| 1 | 401 | 1043 | 2027-05-01 |
| 2 | 402 | 1043 | 2027-05-01 |

### s3_companion_match

پیشنهاد همراهی به مسافر (US-10، اختیاری).

| ستون | نوع | قید | توضیح |
| --- | --- | --- | --- |
| `id` | BIGINT | PK | شناسه ردیف |
| `slot_id` | BIGINT | NOT NULL, UNIQUE, FK s3_volunteer_slot | بازه میزبان |
| `traveler_user_id` | BIGINT | NOT NULL | مسافر |
| `created_at` | TIMESTAMPTZ | NOT NULL | زمان پیشنهاد |

داده نمونه:

| id | slot_id | traveler_user_id | created_at |
| --- | --- | --- | --- |
| 1 | 1 | 201 | 2027-04-20T10:00+03:30 |
| 2 | 2 | 305 | 2027-04-21T10:00+03:30 |

## اندیس‌ها و قیدهای تکمیلی

```sql
-- FR-06.4: one active registration per user and session
CREATE UNIQUE INDEX ON s3_registration (session_id, user_id)
  WHERE status IN ('pending_hold', 'confirmed', 'waitlisted');
CREATE INDEX ON s3_registration (hold_expires_at) WHERE status = 'pending_hold';
CREATE INDEX ON s3_registration (session_id, waitlisted_at) WHERE status = 'waitlisted';
CREATE INDEX ON s3_session (starts_at, place_id);
CREATE INDEX ON s3_outbox_delivery (next_attempt_at) WHERE delivered_at IS NULL;
CREATE INDEX ON s3_registration (group_id) WHERE group_id IS NOT NULL;

ALTER TABLE s3_session
  ADD CHECK (status IN ('draft', 'published', 'cancelling', 'cancelled', 'held')),
  ADD CHECK (capacity BETWEEN 1 AND 100),
  ADD CHECK (ends_at > starts_at);

ALTER TABLE s3_registration
  ADD CHECK (status IN ('waitlisted', 'pending_hold', 'confirmed', 'expired',
                        'cancelled', 'cancelled_by_session', 'attended', 'absent')),
  ADD CHECK (status_before_cancel IN ('waitlisted', 'pending_hold', 'confirmed')),
  ADD CHECK ((status = 'cancelled_by_session') = (status_before_cancel IS NOT NULL)),
  ADD CHECK (status <> 'pending_hold' OR hold_expires_at IS NOT NULL),
  ADD CHECK (status <> 'waitlisted' OR waitlisted_at IS NOT NULL),
  -- DE-04: groups never enter the waitlist
  ADD CHECK (group_id IS NULL OR (status <> 'waitlisted'
             AND status_before_cancel IS DISTINCT FROM 'waitlisted'));

ALTER TABLE s3_review_permit
  ADD CHECK (audience IN ('s5a', 's5b'));
```

حالت «رد شده» ثبت‌نام طبق مدل حالت هیچ رکوردی نمی‌سازد، پس در `status` نیامده است.

## قرارداد و داده

| فیلد پاسخ | منبع |
| --- | --- |
| `session_id`, `starts_at`, `ends_at`, `place_id`, `status`, `capacity` | ستون‌های `s3_session` |
| `title`, `category` | `s3_event` |
| `remaining_capacity` | `capacity` منهای تعداد `pending_hold` و `confirmed` در `s3_registration` |
| `event_id`, `version` در رخدادها | `s3_outbox_event.id` و `entity_version` |
| `program_id` | `s3_event.id` |
| `organizer_id` | `s3_event.organizer_user_id` |
| `status` و `programs` برگزارکننده | `s3_organizer_request.status` و `s3_event` |
| مجوز: `jti`, `iat`, `exp`, `aud` | `s3_review_permit` (`id`, `issued_at`, `expires_at`, `audience`) |
| مجوز: `place_id` | `s3_session.place_id` |
| رخداد: `changed_at`, `previous`, `current`, `reason` | `s3_outbox_event` (`created_at`, `payload`) |
| رخداد: `change_type`, `session_id` | `s3_outbox_event` (`event_type`, `entity_id`) |
| `permit`, `expires_at` (پاسخ مجوز) | `s3_review_permit.token` و `expires_at` |
| مجوز: `sub`, `session_id` | `s3_registration` (`user_id`, `session_id`) |
| مجوز: `program_id`, `organizer_id` | `s3_event` (`id`, `organizer_user_id`) از راه `s3_session.event_id` |
| مجوز: `iss` | مقدار ثابت `s3` |
| `keys[].kty`, `keys[].crv` | تنظیمات سرویس: مقادیر ثابت `OKP` و `Ed25519` |
| `keys[].alg`, `keys[].use` | تنظیمات سرویس: مقادیر ثابت `EdDSA` و `sig` |
| `keys[].kid` | تنظیمات سرویس: شناسه‌ی هر کلید امضا |
| `keys[].x` | تنظیمات سرویس: کلید عمومی همان `kid` (base64url) |

کلیدها در پایگاه داده ذخیره نمی‌شوند. کلید خصوصی در secretهای سرویس است و در مخزن قرار نمی‌گیرد. کلید عمومی تعویض‌شده دست‌کم ۶۰ روز در فهرست `GET /review-permit-keys` می‌ماند.
