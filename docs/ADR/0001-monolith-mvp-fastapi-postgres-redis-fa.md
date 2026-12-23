## معماری مونولیت ماژولار برای MVP + FastAPI/PostgreSQL/Redis

- وضعیت: پذیرفته‌شده
- تاریخ: 2025-11-16


### زمینه و مسئله
- نیاز به تحویل سریع MVP با ریسک پایین و سادگی استقرار/پشتیبانی برای تیم کوچک.
- دامنه شامل: بیماران/سوابق، آپلود DICOM، پیش‌بینی پایه، گزارش ساده، RBAC، مانیتورینگ سلامت.


### تصمیم
- بک‌اند به‌صورت مونولیت ماژولار (FastAPI) با لایه‌های `api/schemas/services/models/core` پیاده‌سازی شود.
- پایگاه‌داده PostgreSQL با SQLAlchemy Async؛ کش/ریت‌لیمیت Redis.
- فرانت‌اند React+TS+Vite+Tailwind؛ پنل ادمین جدا ولی هم‌تراز.


### گزینه‌های بررسی‌شده
- میکروسرویس‌ها: استقلال و مقیاس بهتر، اما پیچیدگی DevOps/Observability/تراکنش توزیع‌شده بالا (رد در MVP).
- سرورلس: مقیاس خودکار و پرداخت به‌ازای مصرف، اما سردشدن/محدودیت اجرا/OBS پیچیده (گزینشی برای کارهای خاص در آینده).


### پیامدها
- مثبت: توسعه سریع، دیپلوی ساده، تست و اشکال‌زدایی آسان، هزینه عملیاتی کمتر.
- منفی: نیاز به انشقاق در رشد بار/تیم؛ احتمال بزرگ‌شدن واحد دیپلوی.
- معیار بازبینی: عبور از آستانه‌های ظرفیت (RPS/CPU) یا نیاز به استقلال تیمی → جداسازی سرویس‌های Imaging/Predictions/Reporting.


### پیاده‌سازی و گام‌ها
- ساخت ماژول‌ها طبق ساختار فعلی؛ جلوگیری از N+1 و افزودن ایندکس‌ها.
- فعال‌سازی Redis برای کش و Rate Limiting (انجام شد).
- مستندسازی مسیر انشقاق (C4 Container در `MACRO_ARCHITECTURE_AND_DIAGRAMS_FA.md`).


### ارجاعات
- `docs/architecture/MACRO_ARCHITECTURE_AND_DIAGRAMS_FA.md`
- `docs/architecture/ARCHITECTURE_TECH_FA.md`
- `docs/development/PERFORMANCE_SCALABILITY_SLA_FA.md`
- `docs/security/SECRETS_AND_RATELIMITING_FA.md`


