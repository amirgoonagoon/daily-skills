---
name: transitions-ui
description: "Transitions.dev — نسخهٔ بومی amirai: کتابخانهٔ ۴۸+ ترنزیشن آمادهٔ UI از Jakub Antalik (transitions.dev) با مقیاس توکن موشن (مدت/easing/فاصله/scale/blur)، ایندکس کامل رسپی‌ها بر اساس خانواده، و مقادیر دقیق هر رسپی در references/recipe-specs.json. هر وقت در خروجی بصری امیر (ویجت چت، Space، صفحهٔ وب، کامپوننت) انیمیشن/ترنزیشن می‌گذاری یا موشن موجود را پولیش می‌کنی، مقادیر را از همین‌جا بردار، نه از حافظه و حدس. مکمل design-craft است، نه جایگزینش."
---

# Transitions.dev — نسخهٔ بومی amirai

منبع: transitions.dev ساختهٔ Jakub Antalik. توزیع رسمی‌اش دو بخش دارد: (۱) کتابخانهٔ رسپی‌ها (مقادیر موشن) که نسخهٔ رایگانش کامل این‌جا لوکال است، و (۲) یک CLI به نام `transitions-agent` (پکیج npm، نسخهٔ 0.11.2 بررسی شد) که کدبیس را اسکن و با سرویس هاست‌شدهٔ خودش فیکس پیشنهاد می‌کند. **CLI را پیش‌فرض اجرا نکن** — فیکسش فایل‌های پروژه را به api.transitions.dev می‌فرستد و لایسنس می‌خواهد؛ اجرایش فقط با دستور صریح امیر و کارت تأیید. ارزش لوکال این اسکیل = رسپی‌ها و مقیاس توکن، که مستقل از آن سرویس قابل استفاده‌اند. **به‌روزرسانی ۲۰۲۶-۱۱-۳۰:** پیاده‌سازی کامل ۳۵ رسپی هم از صفحه‌های عمومی خود سایت گرفته و لوکال شده (پوشهٔ `references/impl/`) و ست skill-format ریپوی گیت‌هاب فروشنده (هر ۳۸ رسپی) هم پس از تأیید صریح امیر در `references/skill-format/` نشسته است — وضعیت دقیق هر رسپی در بخش «وضعیت پیاده‌سازی کامل» پایین است.

## کِی استفاده کن
- هر خروجی تعاملی برای امیر که باز/بسته‌شدن، هاور، تغییر حالت یا فیدبک دارد (ویجت، Space، صفحه، کامپوننت).
- وقتی موشن موجود «جیغ» یا ناهماهنگ است: مقادیر را روی مقیاس توکن پایین بنشان.
- مقادیر دقیق هر رسپی (همهٔ CSS variableها) در `references/recipe-specs.json` است؛ این فایل فقط ایندکس و قواعد است.

## مقیاس توکن موشن (هستهٔ سیستم)
- **مدت‌ها:** stagger ‏40ms · micro ‏80ms · quick ‏150ms (بستن مودال/دراپ‌داون، تول‌تیپ) · fast ‏250ms (بازشدن‌ها، جابه‌جایی تب/صفحه) · medium ‏350ms (بستن پنل/توست) · slow ‏400ms (بازشدن پنل، reveal) · very-slow ‏500ms (لحظه‌های تأکیدی، بج، تیک موفقیت)
- **Easing اصلی:** `cubic-bezier(0.22, 1, 0.36, 1)` برای تقریباً همهٔ باز/بسته‌ها؛ bounce ملایم `cubic-bezier(0.34, 1.36, 0.64, 1)` (پاپ بج) و bounce قوی `cubic-bezier(0.34, 3.85, 0.64, 1)` (برگشت هاور آواتار)؛ linear فقط برای لوپ‌ها (shimmer/pulse/spinner).
- **فاصله‌ها:** 4/6/8/12/30px · **Scale شروع:** مودال 0.96، دراپ‌داون 0.97، تول‌تیپ 0.98، بستن دراپ‌داون 0.99 · **Blur ورود/خروج:** 2px پایه، 3px صفحه/متن، 8px تیک موفقیت.
- **اصل نامتقارن:** بستن همیشه سریع‌تر از بازشدن است (مودال: باز 250 / بستن 150). خروج (exit) همیشه انیمیشن دارد؛ هیچ‌چیز نباید «پاپ» و ناگهان غیب شود.

## ایندکس رسپی‌ها بر اساس خانواده (۳۶ رایگان با اسپک کامل + پرو)
نام لاتین = slug سایت؛ صفحهٔ زنده: `transitions.dev/studio.html?lib=<page>`؛ hook = کلاس پایهٔ کتابخانه (`t-*`).

### Surface — باز/بسته‌شونده (بستن سریع‌تر)
| رسپی | کاربرد | باز/بستن | hook |
|---|---|---|---|
| Modal open / close (`modal`) | دیالوگ و اوورلی مرکزی | 250/150ms | `t-modal` |
| Menu dropdown (`menu-dropdown`) | منو/پاپ‌اور که از روی تریگر رشد می‌کند (transform-origin روی تریگر) | 250/150ms | `t-dropdown` |
| Tooltip open/close (`tooltip`) | تول‌تیپ گروهی روی ردیف آیکون‌ها | 150/50ms + delay ‏80ms | `t-tt-group` |
| Toast open / close (`toast`) | توست و اسنک‌بار از لبهٔ پایین | 350/250ms | `t-toast` |
| Panel reveal (`panel-reveal`) | پنل کشویی داخل کانتینر موجود | 400/350ms | `t-panel-slide` |
| Notification badge (`notification-badge`) | بج روی زنگ/اینباکس (اسلاید + پاپ فنری) | pop ‏500/180ms | `t-badge` |
| Plus to menu morph (`plus-menu-morph`) | دکمهٔ + که به خود منو مورف می‌شود | 350/250ms | `t-morph` |
| Banner stacking (`banner-stacking`) | استک بنر/توست به سبک Sonner با عمق و peek | 350/250ms | `t-stack` |

### Symmetric — دوطرفه با زمان یکسان
| رسپی | کاربرد | مدت | hook |
|---|---|---|---|
| Accordion expand (`accordion`) | آکاردئون؛ با `grid-template-rows` ‏0fr→1fr، نه height | 250ms | `t-acc` |
| Tabs sliding (`tabs-sliding`) | قرص فعالِ لغزان در تب‌بار/سگمنتد | 250ms | `t-tabs` |
| Page side-by-side (`page-side-by-side`) | جابه‌جایی بین دو صفحهٔ کنار هم (لیست↔جزئیات، ویزارد) | 250ms | `t-page-slide` |
| Card resize (`card-resize`) | تغییر اندازهٔ کارت هنگام تغییر حالت چیدمان | 300ms | `t-resize` |
| Icon swap (`icon-swap`) | کراس‌فید دو آیکون در یک اسلات (همبرگر↔بستن، خورشید↔ماه) | 250ms | `t-icon-swap` |
| Text states swap (`text-states-swap`) | تعویض متن وضعیت درجا («در حال پردازش…»→«تمام شد») | 150ms | `t-text-swap` |

### Hover — اشاره‌گرمحور
| رسپی | کاربرد | مدت | hook |
|---|---|---|---|
| Avatar group hover (`avatar-group-hover`) | لیفت آیتم هاورشده + همسایه‌ها با falloff و برگشت فنری | 320ms | `t-avatar-group` |
| Card hover tilt (`card-tilt`) | تیلت سه‌بعدی کارت به سمت اشاره‌گر + glare نور | follow ‏400ms / return ‏1000ms | `t-tilt` |
| Learn more hover (`learn-more-hover`) | لینک «بیشتر بدانید» با شورون دنباله‌دار | 350ms | `t-learn` |

### Control — برعکس‌شدن یک بولین
| رسپی | کاربرد | مدت | hook |
|---|---|---|---|
| Toggle (`toggle`) | سوییچ روشن/خاموش با overshoot | 350ms | `t-toggle` |
| Checkbox check (`checkbox-check`) | چک‌باکس؛ کشیده‌شدن تیک با stroke | باکس 150 / کشیدن 350ms | `t-check` |
| Like button (`like-button`) | لایک/قلب با پاپ و ذرات جشن کوچک | pop ‏350ms | `t-like` |

### Feedback — لحظهٔ یک‌باره
| رسپی | کاربرد | مدت | hook |
|---|---|---|---|
| Error state shake (`error-state-shake`) | شیک خطای اعتبارسنجی فرم (۶px/۴px) | سگمنت 80/60ms | `t-input-wrap` |
| Input clear with dissolve (`input-clear-dissolve`) | پاک‌کردن فیلد با پرواز و dissolve حروف | کل 1000ms | `t-clear` |
| Success check (`success-check`) | تأیید موفقیت (پرداخت، آپلود، ارسال) — چرخش + رسم مسیر تیک | 500ms | `t-success-check` |
| Spinning counter (`spinning-counter`) | شمارندهٔ چرخان (امتیاز، KPI) با stagger ارقام | گام 130ms | `t-reel` |
| Number pop-in (`number-pop-in`) | ورود ارقام عددِ به‌روزشده با blur و lift | 600ms | `t-digit-group` |
| Number subtle change (`number-subtle-change`) | تغییر بی‌سروصدای اعداد پرتکرار (داشبورد، آمار زنده) | 455ms | `t-subtle-number` |
| Streaming text (`streaming-text`) | متن استریمی کلمه‌به‌کلمه (خروجی مدل) | فید 350ms | `t-stream` |
| Texts reveal (`texts-reveal`) | تیتر + خط پشتیبان با stagger و blur صعودی | 500ms، stagger ‏40ms | `t-stagger` |

### Loop — پیوسته
| رسپی | کاربرد | مدت | hook |
|---|---|---|---|
| Skeleton loader and reveal (`skeleton-reveal`) | پالس اسکلتون بعد reveal محتوا با blur | پالس 1000 / reveal ‏400ms | `t-skel` |
| Shimmer text (`shimmer-text`) | لیبل «در حال فکر کردن/تولید…» براق | 2000ms linear | `t-shimmer` |
| Thinking states (`thinking-states`) | خط وضعیت ایجنت («در حال اجرای دستور…») | hold ‏2000ms | `t-think` |
| Reasoning stream (`reasoning-stream`) | پخش استریم استدلال، دو خط در هر گام | گام 500ms | `t-reason` |
| Matrix dot loader (`matrix-loader`) | لودر ماتریس نقطه‌ای ۴×۴ | چرخه 1200ms | `t-matrix` |

### فقط در اسپک (هنوز در فهرست تشخیص اسکنر نیست — پیاده‌سازی کامل لوکال ندارد)
- Text morph (`text-morph`، ‏180ms، `t-morph`) — تغییر لیبل با حروف مشترک اول/آخر («Copy code»→«Copied»).
- Text swap soft (`text-swap-soft`، ‏200ms، `t-text-soft`) — تعویض مقدار بدون حرکت (مبلغ نمودار با تغییر دوره).
- Donut chart (`donut-chart`، ‏400ms، `t-donut`) — مورف سگمنت‌های دونات با گپ و گوشهٔ نرم.

### Pro — فقط شناسایی، سورس لوکال ندارد (قفل فروشنده)
سورس این ۱۱ رسپی نزد سرویس پولی فروشنده می‌ماند و در پکیج npm نیست؛ صفحه‌های عمومی‌شان در سایت هم صریحاً تیزرند («سورس کامل فقط در Pro skill و پکیج پولی است») و هیچ کدی منتشر نمی‌کنند — پس گرفته نشدند و دور زدنی هم در کار نیست: Gooey plus menu، ‏Image open tilt، ‏Image gen placeholder، ‏Smoky dissolve (حذف دودی)، ‏Drag & drop physics، ‏Confetti burst، ‏Card stack hover، ‏Pro gradient text، ‏Organic shimmer، ‏Spinner→check morph، ‏Get Pro button.
**استثنا:** To-do reorder و Magnetic slider که برچسب Pro دارند، برخلاف این‌ها کد کاملشان را در صفحهٔ عمومی خودشان منتشر می‌کنند — هر دو گرفته و در `references/impl/` نصب شده‌اند.

## وضعیت پیاده‌سازی کامل (به‌روزرسانی ۲۰۲۶-۱۱-۳۰)
از ۴۹ رسپی ایندکس: **۳۸ پیاده‌سازی کامل لوکال** · **۱۱ قفل فروشنده (Pro)**. (به‌روزرسانی دوم ۲۰۲۶-۱۱-۳۰: ست skill-format ریپو هم پس از تأیید صریح امیر پردازش شد و ۳ رسپیِ فقط‌اسپک قبلی کامل شدند.)

- **پیاده‌سازی کامل — ۳۵ رسپی:** از صفحه‌های عمومی `transitions.dev/transitions/<slug>/` گرفته شده‌اند؛ هر فایل در `references/impl/<slug>.html` متن کامل همان صفحه است: CSS کامنت‌دار با راهنمای استفاده + نسخهٔ React خودکفا + دموی زندهٔ صفحه. اسلاگ فایل‌ها (با نام ایندکس بالا): ‏3d-tilt (= Card hover tilt)، ‏accordion، ‏avatar-group-hover، ‏banner-stacking، ‏card-resize، ‏checkbox-check، ‏dropdown-menu-morph (= Plus to menu morph)، ‏error-state-shake، ‏icon-swap، ‏input-clear-with-dissolve، ‏learn-more-hover، ‏like-button، ‏magnetic-slider، ‏matrix-dot-loader (= Matrix dot loader)، ‏menu-dropdown، ‏modal-open-close (= Modal)، ‏notification-badge، ‏number-pop-in، ‏number-subtle-change، ‏page-side-by-side، ‏panel-reveal، ‏reasoning-stream، ‏shimmer-text، ‏skeleton-loader-and-reveal (= Skeleton)، ‏spinning-counter، ‏streaming-text، ‏success-check، ‏tabs-sliding، ‏text-states-swap، ‏texts-reveal، ‏thinking-states، ‏to-do-reorder، ‏toast-open-close (= Toast)، ‏toggle، ‏tooltip-open-close (= Tooltip). برای استفاده، کد را از همین فایل‌ها بردار؛ مقادیر توکن همچنان از `references/recipe-specs.json`.
- **قالب skill-format از ریپو — هر ۳۸ رسپی رایگان:** ست `skills/transitions-dev/` ریپوی گیت‌هاب فروشنده (۳۸ سند رسپی با کد کامل + `_root.css` مشترک + SKILL.md خود ست) پس از تأیید صریح امیر (۲۰۲۶-۱۱-۳۰) با اسکن امنیتی متنی پردازش و در `references/skill-format/` نصب شد. این ست هر ۳۶ رسپی رایگان + To-do reorder و Magnetic slider را پوشش می‌دهد و **۳ رسپی‌ای که صفحهٔ سایت نداشتند — Text morph (فایل 33)، ‏Text swap soft (فایل 34)، ‏Donut chart (فایل 35) — حالا پیاده‌سازی کامل لوکال دارند**. اسکیل دوم ریپو، `transitions-polish`، هم به‌صورت اسکیل مستقل جدا نصب شده است.
- **قفل فروشنده — ۱۱ رسپی Pro:** بخش Pro بالا؛ سورس فقط در Pro skill پولی است و عمومی منتشر نشده.

## نسبت با قواعد design-craft (صادقانه)
- **هم‌سو:** قانون «`transition: all` ممنوع» — این کتابخانه خودش `transition: all` را **نقص** می‌داند و در اسکنش پرچم می‌کند و جایگزین دقیق (فقط پراپرتی‌هایی که واقعاً تغییر می‌کنند) پیشنهاد می‌دهد. هستهٔ موشن هم transform/opacity/scale است، دقیقاً خط design-craft. گارد `prefers-reduced-motion` هم جزو درمان استانداردش (polish) است.
- **تفاوت ۱ — blur:** تقریباً همهٔ رسپی‌ها در ورود/خروج از `filter: blur()` کوچک (۱ تا ۳px، تیک موفقیت تا ۸–۱۰px) استفاده می‌کنند؛ یعنی از خط سخت «فقط transform/opacity» design-craft کمی بیرون است. در خروجی‌های امیر: blur را فقط برای ورود/خروج و در همین مقیاس کوچک نگه دار، نه برای حالت ماندگار.
- **تفاوت ۲ — چند انیمیشن چیدمانِ عمدی:** `card-resize` عمداً width/height را انیمیت می‌کند، آکاردئون `grid-template-rows` را (به‌جای height)، و قرص تب width را. این‌ها استثنای طراحی‌شده‌اند، نه الگوی پیش‌فرض؛ بیرون از همین سه مورد، انیمیشن layout ممنوع می‌ماند.
- در ویجت‌های چت، متغیرهای تم `--hatch-widget-*` حاکم‌اند؛ توکن‌های این کتابخانه را روی همان تم سوار کن و رنگ‌های پیش‌فرض رسپی‌ها (مثلاً خاکستری‌های shimmer) را سخت‌کد نکن.

## فایل‌های مرجع (داخل همین اسکیل)
- `references/impl/<slug>.html` — پیاده‌سازی کامل ۳۵ رسپی (CSS کامنت‌دار + نسخهٔ React خودکفا)، گرفته‌شده از صفحه‌های عمومی سایت. فهرست و نگاشت اسلاگ‌ها در بخش «وضعیت پیاده‌سازی کامل».
- `references/skill-format/` — ست skill-format ریپو: ۳۸ سند رسپی (`01-card-resize.md` تا `38-magnetic-slider.md`، هر کدام کد کامل) + `_root.css` مشترک + `SKILL.md` (مرجع upstream ست). برای Text morph و Text swap soft و Donut chart تنها منبع لوکالِ کد کامل همین‌جاست.
- اسکیل همراه: `transitions-polish` (اسکیل مستقل در custom-skills) — پولیش و ریفاین موشن موجود روی مقیاس توکن همین کتابخانه.
- `references/recipe-specs.json` — اسپک کامل رسمی: ۲۴ توکن موشن + هر ۳۶ رسپی رایگان با «کِی»، hook و همهٔ CSS variableها. منبع مقادیر.
- `references/upstream-skill.md` — متن SKILL.md اصلی فروشنده (برای CLI)؛ راهنمای فلوِ اسکن/فیکس اوست، نه دستور پیش‌فرض ما.
- `references/agent-readme.md` — README پکیج `transitions-agent` (دستورها، حالت‌های polish/revamp، GitHub Action).

## قرنطینه و امنیت
پکیج کامل (tarball + استخراج‌شده) در `~/workspace/tweet-skills/transitions/` است و فقط متنی بررسی شد؛ هیچ کدی اجرا نشد. اسکن امنیتی: کد CLI برای فیکس هاست‌شده به api.transitions.dev وصل می‌شود، با `git`/`gh` کار می‌کند و لایسنس را از env یا `~/.transitions-agent.json` می‌خواند — رفتار مستند خود ابزار است، اما همین‌هاست که اجرایش را منوط به تأیید امیر می‌کند. در فایل‌های رسپی/اسپک هیچ شبکه/اجرای کدی نیست؛ دادهٔ خالص CSS است. صفحه‌های عمومی سایت که برای `references/impl/` گرفته شدند هم اسکن شدند: هیچ fetch/XHR/WebSocket/eval/کوکی‌ای ندارند؛ تنها مورد، خواندن تم از `localStorage.getItem("tdev:theme")` در کروم مشترک صفحه‌هاست. کلون ریپوی گیت‌هاب فروشنده (در قرنطینه، پوشهٔ `repo/`) در بررسی خودکار پرچم ریسک اجرا خورد؛ امیر در ۲۰۲۶-۱۱-۳۰ صریحاً تأیید کرد و پس از آن فقط درخت‌های `skills/` آن — با اسکن امنیتی متنی (در transitions-dev و transitions-polish: هیچ شبکه/eval/دسترسی کردنشال/دستور مخربی نیست؛ تنها URLها ارجاع به خود transitions.dev و نیم‌اسپیس SVG‌اند) — پردازش شدند: ست transitions-dev در `references/skill-format/` همین اسکیل و transitions-polish به‌صورت اسکیل مستقل. درخت سوم ریپو (`transitions-ui-generation`، هارنس دموی فروشنده که JS را با Function constructor اجرا می‌کند) خارج از دامنه بود و کپی نشد. از کلون هیچ فایلی اجرا نشده است.
