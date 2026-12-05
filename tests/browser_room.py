"""Exercise the frozen Godot canvas through normal touch and keyboard input."""
import base64
import io
import os
from urllib.parse import urlsplit
from contextlib import contextmanager

from PIL import Image
from playwright.sync_api import sync_playwright

# A 405 x 720 CSS viewport is an exact 3:4 scale of the 540 x 960 room.
def tap(page, x, y):
    page.touchscreen.tap(round(x * .75), round(y * .75))


def field(page, y, value):
    tap(page, 110, y)
    page.keyboard.press("Control+a")
    page.keyboard.type(value)
    page.keyboard.press("Enter")


def setup(page):
    field(page, 118, os.environ["API_URL"])
    field(page, 170, os.environ["ANON_KEY"])


def pixel(page, x, y, rgb):
    session = page.context.new_cdp_session(page)
    try:
        data = session.send("Page.captureScreenshot", {"format":"png","fromSurface":True})["data"]
    finally:
        session.detach()
    raw = Image.open(io.BytesIO(base64.b64decode(data))).convert("RGB")
    actual = raw.getpixel((round(x * .75), round(y * .75)))
    return max(abs(a-b) for a,b in zip(actual,rgb)) < 9


def wait_pixel(page, x, y, color, label):
    for _ in range(45):
        if pixel(page, x, y, color):
            return
        page.wait_for_timeout(450)
    raise AssertionError(label)


def open_room(page):
    page.goto("http://127.0.0.1:9876")
    page.locator("#canvas").wait_for(state="visible", timeout=60000)
    page.wait_for_timeout(3000)
    wait_pixel(page, 175, 550, (230,166,171), "initial rose avatar")


@contextmanager
def reply(page, path):
    with page.expect_response(lambda r: path in r.url and r.request.method != "OPTIONS",
                              timeout=25000) as pending:
        yield pending


def enter(page, invite=None):
    setup(page)
    if invite:
        field(page, 222, invite)
    with reply(page, "/auth/v1/signup") as auth, reply(page, "/rpc/" + ("join_room" if invite else "create_room")) as room:
        tap(page, 108, 278)
    assert auth.value.ok and room.value.ok
    return auth.value.json()["user"]["id"], room.value.json()


def resume(page, identity):
    with reply(page, "grant_type=refresh_token") as response:
        tap(page, 270, 278)
    assert response.value.ok and response.value.json()["user"]["id"] == identity


def run():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        contexts = [browser.new_context(viewport={"width":405,"height":720}, device_scale_factor=1,
                    has_touch=True, is_mobile=True) for _ in range(2)]
        a, b = [context.new_page() for context in contexts]
        for page in (a,b):
            page.on("response", lambda response: print("HTTP", response.status, urlsplit(response.url).path, flush=True) if (response.status >= 400 or "/auth/" in response.url) else None)
            open_room(page)
            print("PASS initial avatar visible", flush=True)
        first, code = enter(a)
        second, joined = enter(b, code)
        assert first != second and joined == code
        print("PASS two distinct identities joined one room", flush=True)
        def observe():
            for page in (a,b):
                wait_pixel(page, 145, 505, (163,186,217), "Ocean at first rug location")
                wait_pixel(page, 395, 625, (164,196,165), "Sage at second rug location")
        tap(a,430,748)
        tap(a,145,482)
        tap(b,270,748)
        tap(b,395,602)
        observe()
        print("PASS both canvases show both moved avatars in selected outfits", flush=True)
        for context, page, identity in zip(contexts,(a,b),(first,second)):
            context.set_offline(True)
            page.wait_for_timeout(3500)
            context.set_offline(False)
            resume(page, identity)
            page.reload()
            wait_pixel(page,175,550,(230,166,171),"reopened local room")
            setup(page)
            resume(page, identity)
            observe()
        print("PASS each identity resumed after disconnect and reload with reciprocal progress", flush=True)
        browser.close()


if __name__ == "__main__":
    run()
