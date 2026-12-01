---
name: animation-studio
description: استودیوی انیمیشن وب — نسخهٔ بومی amirai: نگاشت خط لولهٔ Sketch → Rig → Tween → Shade → Render روی ۱۳ کتابخانهٔ نصب‌شده در design-tools (mo.js، popmotion، scenejs، kute.js، lax.js، pts، regl/ogl/playcanvas/aframe، dotLottie، gl-transitions) + اتصال به video-edit-stack و HyperFrames برای خروجی ویدیو.
---

# استودیوی انیمیشن (Animation Studio) — نسخهٔ بومی amirai

منبع: توییت @e1genqq («animation design studio in 20 repos»، ۲۰۲۶-۱۱-۳۰). این اسکیل نقشهٔ استفاده از ۱۳ کتابخانهٔ انیمیشن نصب‌شده در `~/workspace/design-tools/` است؛ ۷ آیتم دیگر توییت اپ دسکتاپ‌اند و فقط مرجع‌اند (پایین صفحه).

اصل کار: انیمیشن را در مرورگر/وب می‌سازیم (جایی که این کتابخانه‌ها زندگی می‌کنند)، و وقتی خروجی ویدیو لازم شد از پل HyperFrames / video-edit-stack ردش می‌کنیم (بخش «Render»).

همهٔ کتابخانه‌ها در `~/workspace/design-tools/node_modules/` نصب و لود-وریفای شده‌اند (Node 24). وضعیت لود هر کدام در جدول حکم‌ها آمده؛ «مرورگر-هدف» یعنی در Node خالص API نمی‌دهد و باید داخل صفحهٔ وب (یا محیط headless مرورگر) استفاده شود — نصبش سالم است.

## خط لوله: Sketch → Rig → Tween → Shade → Render

### ۱) Sketch — طرح و هندسهٔ پایه
- **Pts** (`pts` 1.0.3 — لود Node ✓): فضای هندسه و جبر نقطه/خط/فرم برای اسکچ‌های جنراتیو. ورودی: `import { CanvasSpace, Pt, Line, Create } from 'pts'` — `CanvasSpace` روی canvas سوار می‌شود، `Pt` واحد پایهٔ همهٔ محاسبات است.
- **canvas-sketch** (`canvas-sketch` 0.7.8 — لود Node ✓): اسکلت پروژه‌های آرت جنراتیو (تنظیمات ابعاد/DPI/انیمیشن حلقه‌ای و خروجی PNG/GIF/MP4 از خود اسکچ). ورودی: `canvasSketch(sketch, settings)`؛ برای رندر فریم‌به‌فریم وب‌آرت بهترین نقطهٔ شروع است.
- مکمل از بچ لوگو: Paper.js برای مسیرهای بزیه و Zdog برای مارک‌های سه‌بعدی سبک (در `logo-design-studio`).

### ۲) Rig — استخوان‌بندی و آماده‌سازی حرکت
- **Scene.js** (`scenejs` 1.10.3 — لود Node ✓، سازندهٔ `Scene`): تایم‌لاین کی‌فریم به سبک CSS/JS؛ هر آیتم (element/property) یک ترک می‌شود و با `new Scene({...}, { selector: true }).play()` اجرا می‌شود. ریگ اصلی ما برای سکانس‌های چندلایه است: کی‌فریم‌ها را با زمان‌بندی دقیق (delay/iterationCount/direction) تعریف کن.
- **dotLottie Web** (`@lottiefiles/dotlottie-web` 0.83.2 — لود ESM ✓، سازنده‌های `DotLottie`/`DotLottieWorker`): پخش فایل‌های Lottie/.lottie (خروجی استاندارد After Effects/Bodymovin) روی canvas. ریگ آمادهٔ شخصیت/آیکون متحرک وقتی فایل Lottie از قبل هست: `new DotLottie({ autoplay: true, loop: true, canvas, src })`. نسخهٔ Worker برای رندر خارج از نخ اصلی.

### ۳) Tween — میان‌یابی و حرکت
- **Popmotion** (`popmotion` 11.0.5 — لود Node ✓، `animate`/`spring`/`inertia`): موتور فیزیک و تویین پایه. `animate({ from, to, type: 'spring', onUpdate })` برای حرکت‌های طبیعی؛ `spring` و `inertia` برای حس فیزیکی. سبک‌ترین و مطمئن‌ترین انتخاب برای تویین عددی/CSS variable.
- **mo.js** (`@mojs/core` 1.3.0 — نصب ✓، مرورگر-هدف: در Node خطای `self is not defined`): پادشاه burst و انفجار ذره‌ای — `new mojs.Burst({ radius, count, children: { shape: 'polygon' } })`، `mojs.Html` برای تویین DOM، `mojs.Shape`/`ShapeSwirl`/`Stagger`. برای افکت‌های جشن/کلیک/تأکید در UI و اینتروهای PULSEN.
- **KUTE.js** (`kute.js` 2.2.6 — نصب ✓، بیلد مرورگر-هدف: در Node اکسپورت قابل استفاده نمی‌دهد): مورف SVG و تویین پراپرتی‌های عمیق (path morph، فیلتر، متن، اسکرول). ورودی کلاسیک: `KUTE.fromTo(el, { path: p1 }, { path: p2 }).start()` — مورف لوگو و آیکون را با این بزن.
- **lax.js** (`lax.js` 2.0.3 — لود Node ✓، ران‌تایم مرورگر/اسکرول): انیمیشن اسکرول‌محور با اتریبیوت‌های `lax-preset` و درایور اسکرول؛ برای لندینگ و صفحات اسکرولی PULSEN. راه‌اندازی: `lax.init()` + `lax.addDriver('scrollY', () => window.scrollY)`.

### ۴) Shade — سایه‌زنی و WebGL
- **regl** (`regl` 2.1.1 — لود Node ✓، فکتوری): WebGL کم‌حجم و تابعی برای شیدرهای سفارشی؛ `const draw = regl({ frag, vert, uniforms })` و صدا زدن در حلقهٔ رندر. برای پس‌زمینه‌های شیدری و افکت‌های پست.
- **OGL** (`ogl` 1.0.11 — لود Node ✓، `Renderer`/`Program`/`Mesh`/`Flowmap`): WebGL مینیمال مدرن؛ برای هوور-دیستورشن عکس، فلوی موس و شیدرهای تصویری سبک‌تر از three.js است.
- **PlayCanvas** (`playcanvas` 2.24.3 — لود ESM ✓، `Application`/`Entity`): موتور بازی/سه‌بعدی کامل وب (entity-component)؛ وقتی صحنهٔ سه‌بعدی واقعی با فیزیک/نور لازم است، نه فقط شیدر.
- **A-Frame** (`aframe` 1.8.0 — نصب ✓، مرورگر-هدف: نیازمند DOM): ساخت صحنهٔ WebVR/AR با تگ‌های HTML (`<a-scene>`, `<a-entity>`)؛ سریع‌ترین راه نمونهٔ اولیهٔ VR.
- **GL Transitions** (`gl-transitions` 3.4.0 — لود ✓): **کتابخانهٔ ران‌تایم نیست؛ دیتاپکیج است** — آرایه‌ای از ۳۳۹ تعریف ترنزیشن شیدری GLSL (هر آیتم: `name` + `glsl` + پارامترهای پیش‌فرض، مثل Accordion, ButterflyWave, CircleCrop…). شیدر هر ترنزیشن را بردار و در regl/ogl یا در پشتهٔ ویدیو (ffmpeg `xfade` سفارشی/GL) استفاده کن؛ برای ترنزیشن بین دو کلیپ در ویدیوهای PULSEN منبع آمادهٔ شیدر است.

### ۵) Render — خروجی گرفتن
- **مسیر ویدیو (اصلی ما):** انیمیشن وب را با **HyperFrames** به MP4 تبدیل کن — اسکیل‌های `hyperframes` و `hyperframes-cli` (از بچ ویدیو): HTML/CSS/JS را فریم‌به‌فریم با کروم headless می‌گیرد و با FFmpeg می‌چسباند. یعنی هر صحنه‌ای که با mo.js/scenejs/popmotion/pts بسازی، با همان کد می‌شود کلیپ.
- **پشتهٔ کامل ویدیو:** اسکیل `video-edit-stack` — دانلود (yt-dlp) → ترنسکریپت (faster-whisper) → حذف سکوت (auto-editor/silero-vad) → تشخیص کات (PySceneDetect) → ادیت (ffmpeg/MoviePy + OpenTimelineIO) → خروجی. ترنزیشن‌های GLSL این بچ را در مرحلهٔ ادیت به‌عنوان افکت گذار استفاده کن.
- **canvas-sketch** برای خروجی مستقیم فریم (PNG sequence / GIF) از اسکچ‌های جنراتیو؛ بعد مونتاژ با ffmpeg.
- اسنیپت‌ها و رسیپی‌های ترنزیشن UI آماده در اسکیل خواهر: `transitions-ui` (از بچ Transitions.dev — برای میکرواینترکشن‌های UI، نه صحنهٔ انیمیشن).

## ۷ اپ دسکتاپ — فقط مرجع (نصب نشده‌اند)
این‌ها اپلیکیشن دسکتاپ‌اند؛ روی این VM headless نصب/اجرا نمی‌شوند. اگر امیر روی PC خودش خواست، هر کدام این را اضافه می‌کند:
- **OpenToonz** — انیمیشن دوبعدی حرفه‌ای (استودیو جیبلی)؛ سل‌انیمیشن و XSheet کامل.
- **Synfig Studio** — انیمیشن وکتوری دوبعدی با ریگ استخوان (bone) و تویین خودکار.
- **Pencil2D** — فریم‌به‌فریم سنتی، سبک و ساده برای استوری‌بورد و تست حرکت.
- **Krita** — نقاشی دیجیتال + تایم‌لاین انیمیشن رستری؛ برای فریم‌های دستی و بافت.
- **Pixelorama** — پیکسل‌آرت و اسپرایت‌انیمیشن برای بازی/آیکون.
- **LibreSprite** — فورک آزاد Aseprite؛ اسپرایت‌شیت و انیمیشن پیکسلی.
- **Glaxnimate** — ادیتور وکتور انیمیشن، همراه طبیعی Lottie (ساخت/ویرایش فایل‌هایی که dotLottie پخش می‌کند).

## جدول حکم‌ها — هر ۲۰ آیتم
| # | آیتم | حکم |
|---|---|---|
| 1 | OpenToonz | مرجع — اپ دسکتاپ |
| 2 | Synfig | مرجع — اپ دسکتاپ |
| 3 | Pencil2D | مرجع — اپ دسکتاپ |
| 4 | Krita | مرجع — اپ دسکتاپ |
| 5 | Pixelorama | مرجع — اپ دسکتاپ |
| 6 | LibreSprite | مرجع — اپ دسکتاپ |
| 7 | Glaxnimate | مرجع — اپ دسکتاپ |
| 8 | mo.js (`@mojs/core` 1.3.0) | نصب ✓ — مرورگر-هدف (`self is not defined` در Node) |
| 9 | Popmotion (`popmotion` 11.0.5) | نصب ✓ — لود Node ✓ (`animate`/`spring`) |
| 10 | Scene.js (`scenejs` 1.10.3) | نصب ✓ — لود Node ✓؛ نام درست npm همین است (`@daybrush/scene` وجود ندارد) |
| 11 | KUTE.js (`kute.js` 2.2.6) | نصب ✓ — بیلد مرورگر-هدف (در Node اکسپورت نمی‌دهد) |
| 12 | lax.js (`lax.js` 2.0.3) | نصب ✓ — لود Node ✓؛ ران‌تایم اسکرول مرورگر |
| 13 | Pts (`pts` 1.0.3) | نصب ✓ — لود Node ✓ (`Pt`/`CanvasSpace`) |
| 14 | canvas-sketch (`canvas-sketch` 0.7.8) | نصب ✓ — لود Node ✓ |
| 15 | regl (`regl` 2.1.1) | نصب ✓ — لود Node ✓ (فکتوری؛ کانتکست GL موقع ران‌تایم) |
| 16 | OGL (`ogl` 1.0.11) | نصب ✓ — لود Node ✓ (`Renderer`/`Program`) |
| 17 | PlayCanvas (`playcanvas` 2.24.3) | نصب ✓ — لود ESM ✓ (`Application`/`Entity`) |
| 18 | A-Frame (`aframe` 1.8.0) | نصب ✓ — مرورگر-هدف (نیازمند DOM) |
| 19 | dotLottie Web (`@lottiefiles/dotlottie-web` 0.83.2) | نصب ✓ — لود ESM ✓ (`DotLottie`/`DotLottieWorker`) |
| 20 | GL Transitions (`gl-transitions` 3.4.0) | نصب ✓ — دیتاپکیج: ۳۳۹ شیدر GLSL، نه ران‌تایم |

نصب: ۲۰۲۶-۱۱-۳۰، فقط از رجیستری npm در `~/workspace/design-tools/` (بدون کلون/اجرای کد ریپو). جمع: ۱۳ نصب‌شده + ۷ مرجع، ۰ ردشده.
