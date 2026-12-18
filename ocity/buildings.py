"""The buildings of the city and the starter tasks seeded on first /start."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Building:
    key: str
    name: str
    emoji: str
    bridges: tuple[str, ...] = ()
    district: str = "tech"
    base: int = 0  # floors it already had before OCity started counting (a running business is not an empty lot)
    wing_of: str = ""  # a wing of another building: drawn as part of that tower, its floors add to it


# The city's districts, in the order the Mini App lists them.
DISTRICTS: dict[str, tuple[str, str, str]] = {  # key -> (name, emoji, what lives there)
    "downtown": ("مرکز شهر", "💰", "درآمد امروز: کارهایی که همین الان پول می‌سازن"),
    "tech": ("شهرک فناوری", "🚀", "درآمد فردا: مدیرت و محصولاتش"),
    "support": ("منطقه پشتیبانی", "🛠", "به بقیه ساختمون‌ها خدمت می‌دن"),
    "center": ("میدون مرکزی", "🏛", "شهرداری، وصل به همه"),
    "personal": ("محله شخصی", "🏡", "زندگی، سلامتی، خانواده"),
    "future": ("زمین‌های آینده", "🌱", "ایده‌ها، تا وقتی فعال بشن"),
}

BUILDINGS: dict[str, Building] = {
    b.key: b
    for b in [
        Building("cityhall", "شهرداری", "🏛", ("retail", "media", "smarto", "marketing"), "center"),
        Building("retail", "کراکس منیجمنت", "👟", ("retailos", "media", "marketing"), "downtown", 10),
        Building("technician", "کار تکنسینی", "🦷", ("techos", "knowledge"), "downtown", 4),
        Building("tradebot", "ترید بات", "📈", (), "downtown", 3),
        Building("motion", "موشن گرافیک", "🎞", ("media", "marketing"), "downtown"),
        Building("smarto", "مدیرت", "🤖", ("retailos", "techos", "fitness", "marketing", "media"), "tech", 7),
        Building("retailos", "Retail OS", "🛒", ("smarto", "retail"), "tech"),
        Building("techos", "Technician OS", "🔧", ("smarto", "technician", "knowledge"), "tech"),
        Building("fitness", "مدیرت · باشگاه", "💪", ("smarto", "marketing", "media"), "tech", 5, "smarto"),
        Building("media", "Media Hub", "🎬", ("marketing", "retail", "smarto", "fitness"), "support"),
        Building("marketing", "برج مارکتینگ", "📣", ("media", "smarto", "fitness", "retail"), "support"),
        Building("knowledge", "دانش دوره‌ها", "📚", ("technician", "techos"), "support"),
        Building("personal", "زندگی شخصی", "🏠", (), "personal"),
        Building("vault", "گنجینه ایده‌ها", "💡", (), "future"),
    ]
}

BUILDING_KEYS = tuple(BUILDINGS)
DEFAULT_BUILDINGS = dict(BUILDINGS)


def configure(settings: dict[str, dict]) -> None:
    """Apply the Mayor's renames, emoji changes and own buildings on top of the defaults."""
    BUILDINGS.clear()
    BUILDINGS.update(DEFAULT_BUILDINGS)
    for key, s in settings.items():
        base = BUILDINGS.get(key)
        name = (s.get("name") or (base.name if base else key)).strip()
        emoji = (s.get("emoji") or (base.emoji if base else "🏢")).strip()
        district = s.get("district") if s.get("district") in DISTRICTS else (base.district if base else "tech")
        BUILDINGS[key] = Building(key, name, emoji, base.bridges if base else (), district, base.base if base else 0,
                                  base.wing_of if base else "")


def label(key: str) -> str:
    b = BUILDINGS.get(key)
    return f"{b.emoji} {b.name}" if b else key


# The content sprint: the first days push the Mayor to plan and produce
# several days of content in one go instead of thinking about it daily.
CONTENT_SPRINT_STEPS = [
    "برنامه محتوای ماهانه و جدول محتوای آماده رو با /plan برای ربات بفرست",
    "محتواهای ۷ روز آینده رو انتخاب کن (کدوم بیزنس، کدوم محصول، چه فرمتی)",
    "لیست محصولات و آماده‌سازی فیلم‌برداری رو بده به پرسنل",
    "یه بلوک فیلم‌برداری بذار و محتوای چند روز رو یکجا ضبط کن",
    "تدوین و موشن‌گرافی محتواهای ضبط‌شده",
    "زمان‌بندی انتشار محتواهای هفته",
]

# A small, real starting state (from the Mayor's status update), not a giant list.
STARTER_TASKS = [
    # (title, building, board, priority)
    ("پیگیری پرداخت مشتری کراکس که کارش تموم شده", "retail", "waiting", "high"),
    ("پیگیری مشتری دوم کراکس تا به نتیجه برسه", "retail", "today", "high"),
    ("خرید دامین SmartO", "smarto", "construction", "high"),
    ("پیام به تسترهای Fitness OS و گرفتن بازخورد", "fitness", "construction", "normal"),
    ("گزارش روز اول تست ترید بات با حساب واقعی", "tradebot", "today", "normal"),
    ("لیست کلینیک‌های دندانپزشکی برای پیگیری هفتگی", "technician", "construction", "high"),
]


# The motion graphics services: a running income source, its path to steady monthly clients,
# and the leads already open. Seeded once; amounts are rough starting points the Mayor can change.
MOTION_GOAL = "درآمد ماهانه ثابت از خدمات موشن گرافیک"
MOTION_STEPS = [
    "قیمت‌نامه با ۳ پکیج ماهانه (حدود ۲۰، ۳۰ و ۴۰ میلیون تومان) و قیمت تک‌کلیپ از حدود ۲ میلیون",
    "برنامه پورسانت دوستان: ۱۵ تا ۲۰ درصد ماه اول هر مشتری که معرفی کنن، و متن پیامش",
    "فرستادن پیام پورسانت به دوستانی که مشتری می‌شناسن",
    "پکیج‌های تخصصی از نمونه‌کارهای موجود: املاک، طلافروشی، دکوراسیون داخلی",
    "پیج نمونه‌کار: بهترین نمونه‌ی هر حوزه رو پین کن و توی بیو بنویس «سفارش از دایرکت»",
]
MOTION_LEADS = [
    ("مشتری دکوراسیون داخلی (موشن)", "جلسه مشاوره و فرستادن پروپوزال"),
    ("دوست املاکی (موشن)", "نشون دادن نمونه‌کار املاک و پیشنهاد پکیج"),
    ("دوست طلافروش (موشن)", "نشون دادن نمونه‌کار طلافروشی و پیشنهاد پکیج"),
]

# مدیرت (was SmartO): management panels for each trade; Fitness OS is one of its wings.
MODIRAT_GOAL = "پنل‌های مدیرت دست ۳ تا ۵ کاربر واقعی از صنف‌ها، با بازخورد و رضایت‌نامه"
MODIRAT_STEPS = [
    "لیست ۳ تا ۵ نفر از آشناها توی صنف‌های مدیرت (مثلاً باشگاه) برای تست رایگان",
    "پیام دعوت به تست رایگانِ یه‌ماهه (زمان‌دار) برای این آدم‌ها",
    "جلسه مشاوره ۱۵ دقیقه‌ای رایگان با هر نفر، برای فهمیدن دردهاش",
    "راه انداختن پنل برای هر نفر و یه هفته بعد گرفتن بازخورد",
    "آپدیت پنل از روی بازخوردها و گرفتن رضایت‌نامه برای سایت",
]
MODIRAT_COMPANY = "ثبت شرکت برای مدیرت: مدارک، هزینه و زمانش رو بپرس (لازمه برای ورود با پیامک و گرفتن وام)"

# Each building's info shelf starts with what the Mayor already has written down. Seeded once; editable in the Mini App.
# (building, title, body: ready to send to a client as it is, private: the Mayor's own notes, never copied out)
STARTER_NOTES = [
    ("motion", "💰 قیمت‌نامه پکیج‌ها", """🎞 پکیج‌های تولید محتوا و موشن‌گرافی
همه‌ی قیمت‌ها ماهانه و به میلیون تومان است.

۱) پکیج محتوا: ۱۸ تا ۲۰ میلیون
ساخت محتوا؛ انتشار و مدیریت پیج با خودتان.
• ۸ ریل در ماه: ۴ موشن‌گرافی و ۴ تدوین از فیلم‌های شما
• کپشن و هشتگ برای هر محتوا

۲) پکیج مدیریت پیج: ۳۰ تا ۳۵ میلیون ⭐ پیشنهاد ما
• برنامه‌ی محتوای ماهانه
• ۱۲ ریل: ۶ موشن‌گرافی و ۶ تدوین
• ۴ پست یا کاروسل
• استوری روزانه از فیلم‌های شما
• کپشن، هشتگ و انتشار
• یک جلسه‌ی آموزش فیلمبرداری در شروع کار
• ماهی یک بار حضور برای فیلمبرداری

۳) پکیج رشد ویژه: ۴۵ تا ۵۵ میلیون
همه‌ی خدمات پکیج ۲، به‌علاوه‌ی:
• ۱۶ تا ۲۰ ریل، شامل ۴ موشن‌گرافی پیچیده
• هفته‌ای یک بار حضور برای فیلمبرداری
• طراحی محتوای تبلیغاتی
• گزارش ماهانه‌ی عملکرد پیج

🎬 کلیپ تکی
• موشن ساده: ۲ تا ۳ میلیون
• موشن پیچیده: ۵ تا ۷ میلیون

📌 شرایط
• هر محتوا تا ۲ بار اصلاح رایگان دارد؛ اصلاح بیشتر هزینه‌ی جدا دارد.
• حداقل مدت قرارداد ۳ ماه است، با پیش‌پرداخت اول هر ماه.
• راه‌اندازی (کیت برند: انیمیشن لوگو، قالب کاور و زیرنویس) یک بار و ۵ تا ۸ میلیون است؛ با قرارداد ۳ ماهه رایگان.
• جواب دایرکت و کامنت جزو خدمات نیست.""", """⏱ وقت و هزینه
• زمان ساخت: موشن ساده زیر ۱ ساعت، موشن پیچیده زیر ۳ ساعت.
• پکیج ۲ حدود ۲۵ تا ۳۰ ساعت در ماه کار داره، یعنی ساعتی حدود ۱ میلیون.
• کمترین عدد برای تحویل گرفتن کامل پیج: ۳۰ میلیون.
• عددها از روی وقت و تخمین خودمونه، نه بازار. بعد از ۲ تا ۳ پیشنهاد واقعی تنظیمشون کن.

🗣 موقع پیشنهاد
• هر سه پکیج رو نشون بده؛ پکیج ۲ پیشنهاد اصلیه.
• پورسانت معرف: ۱۵ تا ۲۰ درصد ماه اول مشتری.

🎯 سرنخ‌ها
• دکوراسیون داخلی: جلسه‌ی مشاوره
• املاک: دوست در شهر دیگه
• طلافروشی: دوست در شهر دیگه"""),
]
