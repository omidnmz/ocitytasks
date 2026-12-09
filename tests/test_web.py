import asyncio
import hashlib
import hmac
import json
import time
from datetime import time as dtime
from urllib.parse import urlencode

from aiohttp.test_utils import TestClient, TestServer

from ocity.city import CityHall
from ocity.config import Config
from ocity.db import DB
from ocity.web import make_app, verify_init_data

TOKEN = "123:abc"
OWNER = 42


def signed(user_id: int, token: str = TOKEN, auth_date: int | None = None) -> str:
    fields = {"auth_date": str(auth_date or int(time.time())), "user": json.dumps({"id": user_id})}
    check = "\n".join(f"{k}={v}" for k, v in sorted(fields.items()))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    fields["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urlencode(fields)


def test_verify_init_data():
    assert verify_init_data(signed(OWNER), TOKEN)["id"] == OWNER
    assert verify_init_data(signed(OWNER, token="other"), TOKEN) is None
    assert verify_init_data(signed(OWNER, auth_date=int(time.time()) - 3 * 86400), TOKEN) is None
    assert verify_init_data("", TOKEN) is None


def run(coro_fn):
    city = CityHall(DB(":memory:"), Config(quiet_windows=[(dtime(18, 30), dtime(20, 0))]))

    async def main():
        client = TestClient(TestServer(make_app(city, TOKEN, lambda: OWNER)))
        await client.start_server()
        try:
            await coro_fn(client, city)
        finally:
            await client.close()

    asyncio.run(main())


def test_api_rejects_strangers_and_serves_the_owner():
    async def check(client, city):
        r = await client.get("/api/state", headers={"X-Init-Data": signed(7)})
        assert r.status == 403
        r = await client.get("/api/state", headers={"X-Init-Data": signed(OWNER)})
        data = await r.json()
        assert r.status == 200 and data["buildings"][0]["key"] == "media"
        r = await client.get("/")
        assert r.status == 200 and "OCity" in await r.text()
    run(check)


def test_api_adds_and_completes_a_task():
    async def check(client, city):
        h = {"X-Init-Data": signed(OWNER)}
        r = await client.post("/api/task", json={"text": "تدوین ریل", "when": "tomorrow"}, headers=h)
        task_id = (await r.json())["id"]
        task = city.db.get_task(task_id)
        assert task.building == "media" and task.due_time
        r = await client.post(f"/api/task/{task_id}/done", json={}, headers=h)
        assert r.status == 200 and city.db.get_task(task_id).status == "done"
        r = await client.post(f"/api/task/{task_id}/explode", json={}, headers=h)
        assert r.status == 400
        state = await (await client.get("/api/state", headers=h)).json()
        assert next(b for b in state["buildings"] if b["key"] == "media")["floors"] == 1
    run(check)


def test_api_renames_and_adds_buildings():
    async def check(client, city):
        h = {"X-Init-Data": signed(OWNER)}
        r = await client.post("/api/building/retail", json={"name": "کراکس شاپ", "emoji": "👟", "priority": True}, headers=h)
        assert r.status == 200
        r = await client.post("/api/building", json={"name": "باغ", "emoji": "🌳"}, headers=h)
        key = (await r.json())["key"]
        r = await client.post("/api/building/nope", json={"name": "x"}, headers=h)
        assert r.status == 404
        data = await (await client.get("/api/state", headers=h)).json()
        by = {b["key"]: b for b in data["buildings"]}
        assert by["retail"]["name"] == "کراکس شاپ" and by["retail"]["emoji"] == "👟" and by["retail"]["priority"]
        assert by[key]["name"] == "باغ" and by[key]["custom"] and not by["retail"]["custom"]
    run(check)


def test_api_takes_a_marketing_plan_and_its_times():
    async def check(client, city):
        h = {"X-Init-Data": signed(OWNER)}
        r = await client.post("/api/plan", json={"text": "hello"}, headers=h)
        assert r.status == 400
        text = "#برند: کراکس\n[ریلز]\n2030-01-10 | سایز | ریل | شات |\n"
        data = await (await client.post("/api/plan", json={"text": text}, headers=h)).json()
        assert data["ok"] and "filming" in data["ask_times"]
        r = await client.post("/api/time", json={"kind": "filming", "at": "10:00"}, headers=h)
        assert r.status == 200
        state = await (await client.get("/api/state", headers=h)).json()
        assert state["media"]["cards"][0]["stage"] == "filming" and state["media"]["times"]["filming"] == "10:00"
        assert "lights" in state and len((await (await client.get("/api/prompts", headers=h)).json())["prompts"]) == 3
    run(check)


def test_browser_login_by_a_one_time_telegram_link():
    city = CityHall(DB(":memory:"), Config())
    sent = []

    async def notify(text, url):
        sent.append(url)

    async def main():
        app = make_app(city, TOKEN, lambda: OWNER, notify, "https://city.example.ir")
        client = TestClient(TestServer(app))
        await client.start_server()
        try:
            h = {"X-OCity": "1"}
            r = await client.get("/api/state", headers=h)
            assert r.status == 403 and (await r.json())["login"] is True
            # the link goes to the fixed site address, whatever Host the request claims
            r = await client.post("/auth/request", headers={"Host": "evil.example"})
            assert r.status == 200 and sent[0].startswith("https://city.example.ir/auth/")
            await client.post("/auth/request")
            assert len(sent) == 1  # one link a minute
            code = sent[0].rsplit("/", 1)[1]
            assert (await client.get(f"/auth/{code}")).status == 200  # a preview only shows the button
            assert (await client.get("/auth/wrong")).status == 410
            r = await client.post(f"/auth/{code}", allow_redirects=False)
            assert r.status == 303
            cookie = r.cookies["ocity_session"].value
            assert (await client.post(f"/auth/{code}", allow_redirects=False)).status == 410  # used up
            jar = {"ocity_session": cookie}
            client.session.cookie_jar.clear()
            assert (await client.get("/api/state", headers=h, cookies=jar)).status == 200
            # the cookie alone, without the header another site can't send, is not enough
            assert (await client.get("/api/state", cookies=jar)).status == 403
            assert (await client.post("/api/logout", headers=h, cookies=jar)).status == 200
            client.session.cookie_jar.clear()
            assert (await client.get("/api/state", headers=h, cookies=jar)).status == 403
        finally:
            await client.close()

    asyncio.run(main())


def test_no_login_without_a_site_address():
    city = CityHall(DB(":memory:"), Config())

    async def main():
        client = TestClient(TestServer(make_app(city, TOKEN, lambda: OWNER)))
        await client.start_server()
        try:
            r = await client.get("/api/state", headers={"X-OCity": "1"})
            assert r.status == 403 and (await r.json())["login"] is False
            assert (await client.post("/auth/request")).status == 404
        finally:
            await client.close()

    asyncio.run(main())


def test_health_answers_while_the_tick_runs():
    async def check(client, city):
        r = await client.get("/health")  # just started: ok even before the first tick
        assert r.status == 200 and await r.text() == "ok"
        from datetime import datetime, timezone
        city.tick(datetime.now(timezone.utc))
        assert (await client.get("/health")).status == 200
    run(check)
