# OCity City Hall

City Hall of OCity: a Telegram task manager that stays with you through the day,
follows up on tasks at the right moment, and learns how you work.

شهرداری OCity: یه دستیار تلگرامی که در طول روز همراهته، کارها رو سر وقت پیگیری
می‌کنه و کم‌کم روال کاری تو رو یاد می‌گیره.

## What it does

- **Quick capture**: write any thought as it comes. Without Claude it still guesses the building from
  its words (کراکس، محتوا، اسمارتو، کلینیک...) and reads times like «فردا ساعت ۶ عصر» or «پنجشنبه».
  If the building is unclear it shows a building picker; if there is no time it asks when to remind
  (in an hour, 18:00, 21:00, tomorrow, this week, no reminder, or a typed time). «ایده: ...» goes to the
  ideas vault with no reminder.
- **Keeping the day**: a build streak (days in a row with at least one ✅) in the morning and evening.
  If you have not opened the bot three hours after the morning brief, it pings with today's most
  important task. Two hours before the evening wrap-up, if nothing is done yet, it offers one task.
- **Stuck tasks**: after 3 postpones the nudge offers ✂️ shrink it (you write a 15-minute first step
  and the big task waits under construction), 👥 give to staff, or 🗑 drop.
- **Weekly review** (`REVIEW_DAY`, Friday) with the morning brief: floors per building, priority
  buildings left alone this week, the most postponed tasks, and ideas waiting in the vault.
- **Today's first task** (کار اول امروز): every morning City Hall picks ONE task, the one closest to money: an open
  loop whose follow-up is due, then a task about getting paid, a client or a sale, then the buildings that earn today.
  It leads the morning brief, `/tasks` and the Mini App; the other tasks are shown faded under «بعد از کار اول» until it is done.
  The pick stays for the whole day.
- **Open loops** (پرونده‌های باز): cards for money owed and things waiting on someone (who, optional amount, next step,
  follow-up date), on a board in City Hall. On the follow-up day the bot reminds with ✅ closed / 📅 tomorrow / 3 days / a week.
  `/loops` lists them, `/loop who | amount | next step | when` adds one (`/loop 3 | | new step | Saturday` edits card 3),
  `/close 3` closes it. Amounts are optional and can be left out.
- **Motion graphics services** (موشن گرافیک): its own downtown building, seeded once with a path to steady monthly
  clients (price sheet with 3 packages, a friends' commission program and its message, niche packages, portfolio fixes)
  and open-loop cards for the current leads. Its weekly marketing plan asks for income ideas like referral commissions.
- **Building info** (🗂 اطلاعات): tapping a building shows two tabs, its tasks and its info shelf. The shelf keeps notes
  for that building (price sheets, ready-made messages, numbers worth having at hand). Each note has a main text with
  📋 copy and 📤 send buttons, ready to go to a client, and a 🔒 private part that is never copied. Notes are added, edited
  and deleted in the Mini App. Motion graphics starts with its package price sheet, with the internal numbers and leads in
  the private part.
- **مدیرت** (was SmartO, site مدیرت.ir): one tower of management panels per trade. Fitness OS is now its wing
  «مدیرت · باشگاه»: drawn as part of the tower, its floors add to it and its tasks show inside it. Retail OS stays its own
  building. Seeded once with a pilot path (3 to 5 acquaintances try it free, a 15-minute consultation with each, feedback
  and a testimonial) and a «register the company» task (needed for SMS login and loans).
- **Buildings that run on their own**: the trading bot's light stays on while it runs (a switch in the building's edit sheet).
  `/ping tradebot` gives a secret link the bot can call every few minutes; once it does, the light follows those pings
  and City Hall warns if they stop for 30 minutes.
- **Morning brief** (default 10:30): top 3 tasks, one waiting item, overdue work, one thing not to do today.
- **Nudges** at a task's own time, or at the hour you usually do that kind of work once it has learned it.
  One tap answers: ✅ done, ⏰ 30 min / 1 hour / tonight / tomorrow, 🧱 stuck, 👥 give to staff.
- **Check-ins** (14:00 and 20:00) over today's tasks that have no time yet.
- **Content sprint**: for the first 3 days it follows up three times a day until several days of content are planned, filmed, edited and scheduled.
- **/plan**: paste a content plan and it becomes dated Media Hub tasks, with prep tasks for staff
- **/path**: each project gets a goal and its steps. Only the next step shows in today's work; ticking it brings the one after. The guide «هی او» in City Hall names each path's next step every morning and nudges a path that hasn't moved for 3 days
- **Reports in City Hall**: every morning brief (and the weekly review) and every evening wrap is kept in City Hall (شهرداری) in the Mini App. With the Mini App set up, Telegram gets only a short line with a «📜 گزارش توی تالار شهر» button that opens that report; without it, the full text comes as before
  two days before. One line per piece works without Claude:
  `2026-11-05 | Crocs | size guide | reel | black and white classics` (date | business | title | format | prep).
  With a Claude key it also reads free-form plans.
  Lines under an item, up to the next item, are its script: the bot hands it over the day before
  publishing as a filming task, and on the publish day. A long plan can be sent as a `.txt` file.
  `docs/media-hub-claude-project.md` sets up a Claude project that writes this handoff each week.
- **/script 12**: show the script of task 12. **/del 12 15**: remove tasks 12 and 15.
  Sending the same plan again updates its tasks instead of duplicating them.
- **Marketing to Media Hub line**: on `MARKETING_DAY` (Friday) the Marketing tower asks for next week's plan
  of each brand page (Crocs, SmartO, Fitness OS). 📣 برنامه مارکتینگ (or the tower in the Mini App) gives
  the text to paste into that brand's marketing chat; its answer, in the fixed `#برند:` template, is pasted back
  and split by itself: daily stories (one a day, no editing, called at `STORY_TIME`), reels that go down the
  Media Hub line (prep, filming on `FILM_DAYS`, editing on `EDIT_DAYS`, publishing) and other tasks to the
  brand's building. The bot asks once what time you film, edit and publish, and remembers it.
- **City Hall calls**: the evening before a filming or editing day (`EVE_TIME`) it says what is coming; on the day
  a 🎬 button opens a one-at-a-time focus mode with the scripts, and after each station it says the next step.
  City Hall itself grows a floor for every day you show up, and each building lights up on a day it gets work done.
- **Content buffer**: pieces filmed and waiting to go out. 3 or more is healthy, 2 means catch up, 0 or 1 is an emergency.
- **Daily digest**: the morning brief and `/tasks` list the buildings waiting for their next step,
  in `BUILDING_PRIORITY` order (Media Hub, Retail, SmartO, Marketing by default).
- **Evening wrap-up** (23:00): what got built, unfinished tasks move to tomorrow with a ✅ button each
  in case one was actually done.
- **Learning**: every task logs when it was planned, when it was really done, how often it was pushed back and how long it took. `/profile` shows what it learned; tell it rules like «جمعه‌ها کار سایت نمی‌کنم».
- **The city**: each ✅ adds a floor to its building; overdue work puts scaffolding on it (`/city`).

Write anything in Persian and Claude turns it into tasks in the right building
(«پنجشنبه ساعت ۶ به Sea Club زنگ بزنم»). Without an API key the bot still runs:
messages become City Hall tasks and briefs use simple templates.

## Run it

1. Create a bot with [@BotFather](https://t.me/BotFather) and copy the token.
2. Get a Claude API key from https://platform.claude.com.
3. On your server:

```bash
git clone https://github.com/omidnmz/ocitytasks.git && cd ocitytasks
cp .env.example .env   # fill TELEGRAM_BOT_TOKEN and ANTHROPIC_API_KEY
docker compose up -d --build
```

4. Send `/start` to your bot. The first chat that does becomes the owner (or set `OWNER_CHAT_ID`).

Without Docker: `pip install -r requirements.txt && python -m ocity`. The bot reads `.env`
from the folder it runs in, so this works the same on Windows:

```bat
cd C:\ocitytasks
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
copy .env.example .env
.venv\Scripts\python -m ocity
```

All times are in `TIMEZONE` (default Asia/Tehran). Set `QUIET_WINDOWS=18:30-20:00`
to keep it silent during busy shop hours. `MARKETING_DAY`, `FILM_DAYS`, `EDIT_DAYS`, `STORY_TIME`, `EVE_TIME` and `BUILDING_PRIORITY`
set the weekly content cycle (see `.env.example`). Data lives in `data/ocity.db` (SQLite).

## Commands

| | |
|---|---|
| `/tasks` | today's work only, short, one button per task (done, snooze, staff, delete) |
| `/buildings` | one next step per building, in priority order |
| `/today` | the full morning brief now |
| `/all` | every open task by board |
| `/city` | buildings, floors, scaffolding |
| `/profile` | learned work patterns and your rules |
| `/plan` | import a content plan |
| `/path` | show the projects' paths, or paste a new one (`#مسیر:` / `#هدف:` and one step per line) |
| `/sprint` | restart the 3-day content sprint |
| `/menu` | show the button menu |

A button menu stays under the chat (کارهای امروز، ساختمون‌ها، گزارش کامل، همه کارها، برنامه محتوا،
شهر، روال من، راهنما), so none of these has to be typed. `/all` ends with 🧹 a cleanup list:
tap a task there to delete it.

## Development

```bash
pip install -r requirements-dev.txt
pytest
```

`ocity/city.py` holds all the logic (no Telegram), `ocity/bot.py` is the Telegram layer,
`ocity/learning.py` builds the work profile, `ocity/ai.py` talks to Claude.

## The city Mini App

Set `WEBAPP_URL` and the bot also serves a graphical city inside Telegram: towers per building,
scaffolding on overdue work, today's tasks with one-tap done, snooze, staff and delete, and a
new-task form. The city is split into districts: downtown (today's income: Crocs Management,
technician work, the trade bot), the tech park (SmartO and its products Retail OS, Technician OS and
Fitness OS), support (Media Hub, marketing, course knowledge), the central square, personal life and
future lots for ideas. Tap a district or pinch to zoom; glowing skybridges show which buildings serve
each other. Running businesses start with the floors they already have. The Buildings tab lists every
building by district; there you can rename it, change its emoji or district, star it, or add a new one. Setup on a Windows server:
`docs/mini-app.md`.

The same page works as a website on your own subdomain (`SITE_URL`): you log in with a one-time link
the bot sends you in Telegram, and `/logout` signs every browser out. See `docs/mini-app.md`.

## Not in this version yet

- Voice messages (needs a speech-to-text service).
