# Changelog — S7 (میراث و تاریخ)

## [0.1.0] - 1405-10-12
### Added
- تعریف نسخه اولیه قرارداد OpenAPI 3.1 برای سرویس S7 (میراث و تاریخ) با ارجاع به `../_shared/components.yaml`.
- افزودن مسیرهای خواندن شناسنامه اثر (`/heritage-sites/{id}`)، اطلاعات بازدید برای S2 (`/heritage-sites/{id}/visiting-info`)، لایه مکانی GeoJSON برای S1 (`/heritage-sites/layer`) و میراث ناملموس برای S3 (`/intangible-heritage` و `/intangible-heritage/{id}`).
- افزودن مسیرهای دوره‌های تاریخی (`/periods`)، تطبیق نام تاریخی (`/historical-names/match`)، پرس‌وجوی مکانی آثار نزدیک مسیر برای S6 (`/heritage-sites/nearby`) و اقلام گنجینه (`/archive-items` و `/archive-items/{id}`).
- افزودن مسیرهای دریافت گزارش آسیب (`/damage-reports`) و رویدادهای رسانه (`/media-events/hidden` و `/media-events/processed`) برای تعامل با S5A/S5B.
- تعریف وب‌هوک‌های خروجی: اطلاعیه تعطیلی برای S4 (`heritageSiteClosurePublished`)، تغییر/حذف قطعی مرجع برای S8A/S8B (`heritageReferenceChanged`)، رخداد نمایه برای S1 (`contentEventPublished`) و نتیجه بررسی گزارش آسیب برای S5A (`damageReportReviewed`).
