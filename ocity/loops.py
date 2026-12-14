"""Open loops: money owed to the Mayor and things left half done with someone else.

Each card says who, how much (optional), the next step and the follow-up date. On that date the bot reminds.
From Telegram: «/loop who | amount | next step | when» adds a card, «/loop 3 | ...» edits card 3, «/close 3» closes it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

from . import capture

PERSIAN_DIGITS = capture.PERSIAN_DIGITS

# words that mean a task is about money: getting paid, a client, a sale
MONEY_WORDS = (
    "پول", "پرداخت", "تسویه", "طلب", "بدهی", "بدهکار", "فاکتور", "صورتحساب", "مشتری", "فروش", "سفارش",
    "قرارداد", "بیعانه", "واریز", "درآمد", "قیمت", "کنسایمنت", "invoice", "payment", "client", "customer",
)


def is_money(text: str) -> bool:
    low = (text or "").lower().replace("‌", " ")
    return any(w in low for w in MONEY_WORDS)


def parse_amount(text: str | None) -> int | None:
    """«۱۲ میلیون», «12.5m», «۸۰۰ هزار», «4,500,000» -> tomans. None for empty or unreadable."""
    if not text:
        return None
    s = str(text).translate(PERSIAN_DIGITS).replace("٫", ".").replace("،", "").replace(",", "").strip().lower()
    m = re.search(r"(\d+(?:\.\d+)?)\s*(میلیارد|میلیون|م\b|m\b|هزار|k\b|ت\b|تومن|تومان)?", s)
    if not m:
        return None
    n = float(m[1])
    unit = m[2] or ""
    if unit == "میلیارد":
        n *= 1_000_000_000
    elif unit in ("میلیون", "م", "m"):
        n *= 1_000_000
    elif unit in ("هزار", "k"):
        n *= 1_000
    return int(n) if n > 0 else None


def money(n: int | None) -> str:
    """Tomans the way people say them: «۱۲ میلیون», «۸۵۰ هزار», «۱۲.۵ میلیون»."""
    if not n:
        return ""
    if n >= 1_000_000:
        v = f"{n / 1_000_000:.1f}".rstrip("0").rstrip(".")
        return f"{v} میلیون تومان"
    if n >= 1_000:
        return f"{n // 1_000} هزار تومان"
    return f"{n} تومان"


@dataclass
class LoopIn:
    """A card as typed after /loop: who | amount | next step | when. Any field may be left empty."""
    loop_id: int | None = None  # set when the first field is a card number: edit that card
    who: str | None = None
    amount: int | None = None
    amount_given: bool = False
    step: str | None = None
    followup: date | None = None


def parse_command(body: str, today: date) -> LoopIn:
    parts = [p.strip() for p in body.split("|")]
    out = LoopIn()
    head = parts[0].lstrip("#").translate(PERSIAN_DIGITS)
    if head.isdigit():
        out.loop_id = int(head)
        parts = parts[1:]
        # «/loop 3 | ...» edits; «/loop 3 who ...» with no bars has nothing to change
    if parts and parts[0]:
        out.who = parts[0][:120]
    if len(parts) > 1 and parts[1]:
        out.amount_given = True
        out.amount = parse_amount(parts[1]) if parts[1] not in ("-", "—", "0", "۰") else None
    if len(parts) > 2 and parts[2]:
        out.step = parts[2][:300]
    if len(parts) > 3 and parts[3]:
        when = capture.parse_when(parts[3], today)
        out.followup = when.day
    return out


HELP = (
    "📂 پرونده‌های باز: طلب‌ها و کارهای نیمه‌تموم با بقیه.\n\n"
    "اضافه کردن:\n/loop کی | مبلغ | قدم بعدی | کی پیگیری کنم\n"
    "مثلاً: /loop مشتری کیش | ۸ میلیون | پیام برای باقی‌مانده | پنجشنبه\n"
    "مبلغ اختیاریه؛ خالیش بذار: /loop مشتری کیش | | پیام بدم | فردا\n\n"
    "ویرایش پرونده ۳: /loop 3 | | قدم بعدی تازه | شنبه\n"
    "بستن پرونده ۳: /close 3\n"
    "روز پیگیری خودم یادت میندازم."
)


# The two loops open when this started (from the Mayor). Amounts are left empty on purpose.
SEEDS = [
    # (who, next step, building)
    ("استند کنسایمنت سی‌کلاب (جنس کراکس)",
     "شمارش مشترک جنس‌های باقی‌مونده با لیست جنس‌هایی که بردم، تا معلوم بشه چقدر فروش رفته و درصدشون چقدر می‌شه",
     "retail"),
    ("مشتری بدهکار (بخشی رو داده، بقیه رو عقب می‌ندازه)",
     "پیام برای باقی‌مونده و گرفتن یه تاریخ قطعی",
     "retail"),
]
