import asyncio
from datetime import datetime, time
from zoneinfo import ZoneInfo

from aiohttp.test_utils import TestClient, TestServer

from ocity.city import CityHall
from ocity.config import Config
from ocity.db import DB
from ocity.web import make_app
from tests.test_web import OWNER, TOKEN, signed

TZ = ZoneInfo("Asia/Tehran")
NOW = datetime(2026, 12, 18, 12, 0, tzinfo=TZ)


def new_city() -> CityHall:
    return CityHall(DB(":memory:"), Config(quiet_windows=[(time(18, 30), time(20, 0))]))


def test_motion_price_sheet_is_seeded_once_with_its_private_notes_apart():
    city = new_city()
    city.seed_notes(NOW)
    city.seed_notes(NOW)
    notes = city.notes_state()["motion"]
    assert len(notes) == 1
    sheet = notes[0]
    assert "پکیج مدیریت پیج: ۳۰ تا ۳۵ میلیون" in sheet["body"]
    assert "کلیپ تکی" in sheet["body"]
    # the internal numbers and leads never sit in the part that gets copied to a client
    assert "ساعتی" not in sheet["body"] and "پورسانت" not in sheet["body"] and "سرنخ" not in sheet["body"]
    assert "پورسانت معرف" in sheet["private"] and "طلافروشی" in sheet["private"]
    assert city.city_state(NOW)["notes"]["motion"][0]["id"] == sheet["id"]


def test_a_deleted_price_sheet_does_not_come_back():
    city = new_city()
    city.seed_notes(NOW)
    city.db.delete_note(city.notes_state()["motion"][0]["id"])
    city.seed_notes(NOW)
    assert "motion" not in city.notes_state()


def test_any_building_keeps_notes_and_they_are_tidied():
    city = new_city()
    note_id = city.add_note("technician", "  کلینیک‌ها  ", NOW, body="دکتر الف   \r\nدکتر ب\n\n", private=" ")
    city.edit_note(note_id, NOW, title="", building="nowhere")
    n = city.notes_state()["technician"][0]
    assert n == {"id": note_id, "title": "یادداشت", "body": "دکتر الف\nدکتر ب", "private": ""}


def test_notes_api_adds_edits_and_deletes():
    city = new_city()

    async def main():
        client = TestClient(TestServer(make_app(city, TOKEN, lambda: OWNER)))
        await client.start_server()
        h = {"X-Init-Data": signed(OWNER)}
        try:
            r = await client.post("/api/note", json={"building": "motion", "title": "متن معرفی", "body": "سلام"}, headers=h)
            note_id = (await r.json())["id"]
            assert (await client.post("/api/note", json={"building": "motion"}, headers=h)).status == 400
            assert (await client.post("/api/note", json={"building": "zzz", "title": "x"}, headers=h)).status == 400
            r = await client.post(f"/api/note/{note_id}/edit", json={"private": "فقط برای من"}, headers=h)
            assert r.status == 200
            state = await (await client.get("/api/state", headers=h)).json()
            assert state["notes"]["motion"][0]["body"] == "سلام"
            assert state["notes"]["motion"][0]["private"] == "فقط برای من"
            assert (await client.post(f"/api/note/{note_id}/delete", headers=h)).status == 200
            assert (await client.post(f"/api/note/{note_id}/delete", headers=h)).status == 404
            assert (await client.post("/api/note", json={"title": "x", "building": "motion"})).status == 403
        finally:
            await client.close()

    asyncio.run(main())
