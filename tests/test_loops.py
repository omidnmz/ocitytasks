import asyncio
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

import pytest

from ocity import loops
from ocity.city import CityHall
from ocity.config import Config
from ocity.db import DB

TZ = ZoneInfo("Asia/Tehran")


def at(day: int, hh: int, mm: int = 0) -> datetime:
    return datetime(2026, 12, day, hh, mm, tzinfo=TZ)


@pytest.fixture
def city():
    return CityHall(DB(":memory:"), Config(quiet_windows=[(time(18, 30), time(20, 0))]))


def test_amounts_are_read_the_way_people_write_them():
    assert loops.parse_amount("۱۲ میلیون") == 12_000_000
    assert loops.parse_amount("12.5m") == 12_500_000
    assert loops.parse_amount("۸۰۰ هزار") == 800_000
    assert loops.parse_amount("4,500,000") == 4_500_000
    assert loops.parse_amount("") is None and loops.parse_amount("نمی‌دونم") is None
    assert loops.money(12_500_000) == "12.5 میلیون تومان"


def test_loop_command_adds_edits_and_leaves_the_amount_out():
    got = loops.parse_command("مشتری کیش | | پیام بدم | فردا", date(2026, 12, 15))
    assert got.who == "مشتری کیش" and got.amount is None and not got.amount_given
    assert got.step == "پیام بدم" and got.followup == date(2026, 12, 16)
    edit = loops.parse_command("3 | | | | شنبه", date(2026, 12, 15))
    assert edit.loop_id == 3 and edit.who is None and edit.followup is not None
    priced = loops.parse_command("سی‌کلاب | ۱۲ میلیون", date(2026, 12, 15))
    assert priced.amount == 12_000_000


def test_seed_loops_once_with_no_amounts(city):
    city.seed_loops(at(15, 9))
    city.seed_loops(at(16, 9))
    items = city.db.open_loops()
    assert len(items) == 2
    assert all(lp.amount is None for lp in items)
    assert "شمارش" in items[0].step and "سی‌کلاب" in items[0].who
    assert "💰" not in city.loop_text(items[1], at(15, 9))


def test_a_loop_is_reminded_on_its_day_once_with_buttons(city):
    lp = city.add_loop("مشتری کیش", at(15, 9), step="پیام بدم", followup=date(2026, 12, 16))
    assert not [m for m in city.tick(at(15, 11)) if m.loop_id]
    city.tick(at(16, 9))  # before the morning brief: nothing yet
    msgs = [m for m in city.tick(at(16, 10, 31)) if m.loop_id == lp.id]
    assert len(msgs) == 1 and "مشتری کیش" in msgs[0].text
    assert not [m for m in city.tick(at(16, 12)) if m.loop_id]


def test_later_and_close(city):
    lp = city.add_loop("مشتری کیش", at(15, 9), followup=date(2026, 12, 15))
    city.loop_later(lp.id, 3, at(15, 12))
    assert city.db.get_loop(lp.id).followup == "2026-12-18"
    assert not city.loops_due(at(16, 12))
    city.close_loop(lp.id, at(16, 12))
    assert not city.db.open_loops()


def test_first_task_is_the_one_closest_to_money_and_stays_for_the_day(city):
    city.add("ضبط ریل", "media", now=at(15, 9), priority="high")
    city.add("آپدیت سایت", "retail", now=at(15, 9))
    money = city.add("فاکتور مشتری کلینیک رو بفرستم", "technician", now=at(15, 9))
    first = city.first_task(at(15, 10))
    assert first["type"] == "task" and first["id"] == money.id and first["why"] == "نزدیک‌ترین کار به پول"
    later = city.add("پرداخت قسط مشتری", "retail", now=at(15, 11))
    assert city.first_task(at(15, 12))["id"] == money.id  # one task a day, it doesn't jump around
    city.done(money.id, at(15, 13))
    assert city.first_task(at(15, 14))["done"]
    assert city.first_task(at(16, 10))["id"] == later.id


def test_a_due_receivable_beats_tasks_and_is_done_when_followed_up(city):
    city.add("فاکتور مشتری کلینیک", "technician", now=at(15, 9))
    lp = city.add_loop("مشتری بدهکار", at(15, 9), step="پیام برای باقی‌مونده", followup=date(2026, 12, 15))
    first = city.first_task(at(15, 10))
    assert first["type"] == "loop" and first["id"] == lp.id
    city.loop_later(lp.id, 3, at(15, 11))
    assert city.first_task(at(15, 12))["done"]


def test_morning_brief_and_today_lead_with_the_first_task(city):
    city.add("ضبط ریل", "media", now=at(15, 9))
    city.add("تسویه با تامین‌کننده", "retail", now=at(15, 9))
    msgs = city.tick(at(15, 10, 30))
    brief = next(m.text for m in msgs if m.report_id and not m.postcard)
    assert "🎯 کار اول امروز" in brief and "تسویه با تامین‌کننده" in brief.split("🎯 کار اول امروز")[1].splitlines()[1]
    assert "📌 بعد از کار اول" in brief
    text, items = city.today_view(at(15, 11))
    assert items[0].title == "تسویه با تامین‌کننده" and "بعدش:" in text
    state = city.city_state(at(15, 11))
    assert state["first"]["title"] == "تسویه با تامین‌کننده" and state["loops"] == []


def test_loop_api_add_edit_later_close():
    from test_web import OWNER, TOKEN, signed
    from aiohttp.test_utils import TestClient, TestServer
    from ocity.web import make_app

    city = CityHall(DB(":memory:"), Config())

    async def main():
        client = TestClient(TestServer(make_app(city, TOKEN, lambda: OWNER)))
        await client.start_server()
        h = {"X-Init-Data": signed(OWNER)}
        try:
            r = await client.post("/api/loop", json={"who": "سی‌کلاب", "amount": "", "step": "شمارش", "followup": "2026-12-20"}, headers=h)
            assert r.status == 200
            lp = city.db.open_loops()[0]
            assert lp.amount is None and lp.followup == "2026-12-20"
            r = await client.post(f"/api/loop/{lp.id}/edit", json={"amount": "۱۲ میلیون", "paid": "۲ میلیون"}, headers=h)
            assert r.status == 200 and city.db.get_loop(lp.id).left == 10_000_000
            r = await client.post(f"/api/loop/{lp.id}/later", json={"days": 3}, headers=h)
            assert r.status == 200
            r = await client.post(f"/api/loop/{lp.id}/close", json={}, headers=h)
            assert r.status == 200 and not city.db.open_loops()
            assert (await client.post("/api/loop", json={"who": "x"})).status == 403
        finally:
            await client.close()

    asyncio.run(main())


def test_the_trading_bot_stays_lit_while_it_runs_and_warns_when_its_pings_stop(city):
    assert "tradebot" in city.lit_buildings(at(15, 9))  # on from the start, no tasks needed
    assert "tradebot" not in city.dark_days(at(15, 9))
    city.heartbeat("tradebot", at(15, 9))
    assert "tradebot" in city.lit_buildings(at(15, 9, 20))
    assert not city.heartbeat_alerts(at(15, 9, 20))
    assert "tradebot" not in city.lit_buildings(at(15, 9, 45))
    alerts = city.heartbeat_alerts(at(15, 9, 45))
    assert len(alerts) == 1 and "ترید بات" in alerts[0].text
    assert not city.heartbeat_alerts(at(15, 10))  # once
    city.update_building("tradebot", running=False)
    assert "tradebot" not in city.lit_buildings(at(15, 9, 10))


def test_ping_link_needs_its_secret():
    from test_web import OWNER, TOKEN
    from aiohttp.test_utils import TestClient, TestServer
    from ocity.web import make_app, ping_secret

    city = CityHall(DB(":memory:"), Config())

    async def main():
        client = TestClient(TestServer(make_app(city, TOKEN, lambda: OWNER)))
        await client.start_server()
        try:
            assert (await client.get("/ping/tradebot/wrong")).status == 403
            assert (await client.get(f"/ping/tradebot/{ping_secret(TOKEN, 'tradebot')}")).status == 200
            assert city.heartbeat_at("tradebot") is not None
        finally:
            await client.close()

    asyncio.run(main())


def test_motion_graphics_gets_its_building_path_and_leads_once(city):
    from ocity.capture import guess_building
    city.seed_motion(at(15, 9))
    city.seed_motion(at(16, 9))
    paths = [p for p in city.db.active_paths() if p["building"] == "motion"]
    assert len(paths) == 1
    steps = city.db.path_steps(paths[0]["id"])
    assert len(steps) == 5 and steps[0].status == "open" and "پکیج" in steps[0].title
    assert any("پورسانت" in s.title for s in steps)
    leads = [lp for lp in city.db.open_loops() if lp.building == "motion"]
    assert len(leads) == 3 and all(lp.amount is None for lp in leads)
    assert guess_building("پیام پورسانت به علی") == "motion"
    assert guess_building("تدوین ریل موشن") == "media"


def test_smarto_is_modirat_with_fitness_as_its_wing(city):
    from ocity.buildings import BUILDINGS
    assert BUILDINGS["smarto"].name == "مدیرت" and BUILDINGS["fitness"].wing_of == "smarto"
    assert BUILDINGS["retailos"].wing_of == ""  # Retail OS stays its own building
    t = city.add("پیام به تسترهای باشگاه", "fitness", now=at(15, 9))
    city.done(city.add("فیکس لاگین", "fitness", now=at(15, 9)).id, at(15, 10))
    state = city.city_state(at(15, 11))
    tower = next(b for b in state["buildings"] if b["key"] == "smarto")
    wing = next(b for b in state["buildings"] if b["key"] == "fitness")
    assert tower["wings"] == ["fitness"] and wing["wing_of"] == "smarto"
    assert t.id in [x["id"] for x in tower["tasks"]]
    assert tower["floors"] == city.floors()["smarto"] + city.floors()["fitness"]


def test_modirat_gets_its_pilot_path_and_company_registration_once(city):
    city.seed_modirat(at(15, 9))
    city.seed_modirat(at(16, 9))
    paths = [p for p in city.db.active_paths() if p["building"] == "smarto"]
    assert len(paths) == 1
    steps = city.db.path_steps(paths[0]["id"])
    assert any("۱۵ دقیقه" in s.title for s in steps) and "تست رایگان" in steps[0].title
    company = [t for t in city.db.open_tasks() if "ثبت شرکت" in t.title]
    assert len(company) == 1 and company[0].building == "smarto"
