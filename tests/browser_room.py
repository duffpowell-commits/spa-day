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


def capture(page):
    session = page.context.new_cdp_session(page)
    try:
        data = session.send("Page.captureScreenshot", {"format":"png","fromSurface":True})["data"]
    finally:
        session.detach()
    return Image.open(io.BytesIO(base64.b64decode(data))).convert("RGB")


def matches(frame, x, y, rgb):
    actual = frame.getpixel((round(x * .75), round(y * .75)))
    return max(abs(a-b) for a,b in zip(actual,rgb)) < 9


def wait_pixel(page, x, y, color, label):
    for _ in range(45):
        if matches(capture(page), x, y, color):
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
        rose = (230, 166, 171)
        rug = (245, 229, 207)
        ocean = (163, 186, 217)
        sage = (164, 196, 165)

        def observe(first_moved, second_moved):
            # Read all four probes from one frame per client. Bare rug at a
            # destination excludes a preexisting avatar; at its origin it
            # excludes both a stale Rose and a recolored stationary avatar.
            probes = [
                (175, 550, rug if first_moved else rose),
                (365, 550, rug if second_moved else rose),
                (145, 505, ocean if first_moved else rug),
                (395, 625, sage if second_moved else rug),
            ]
            for client, page in enumerate((a, b), start=1):
                for _ in range(45):
                    frame = capture(page)
                    if all(matches(frame, *probe) for probe in probes):
                        break
                    page.wait_for_timeout(450)
                else:
                    raise AssertionError(f"client {client} scene mismatch: {first_moved=}, {second_moved=}")

        observe(False, False)
        print("PASS both origins Rose and both destinations bare on both clients", flush=True)
        tap(a,430,748)
        tap(a,145,482)
        observe(True, False)
        print("PASS first move visible on both clients; second avatar stationary", flush=True)
        tap(b,270,748)
        tap(b,395,602)
        observe(True, True)
        print("PASS reciprocal moves: both origins bare and both destination outfits visible", flush=True)
        for context, page, identity in zip(contexts,(a,b),(first,second)):
            context.set_offline(True)
            page.wait_for_timeout(3500)
            context.set_offline(False)
            resume(page, identity)
            page.reload()
            wait_pixel(page,175,550,(230,166,171),"reopened local room")
            setup(page)
            resume(page, identity)
            observe(True, True)
        print("PASS manual resume after disconnect and after reload: both original identities and moved outfits", flush=True)
        browser.close()


if __name__ == "__main__":
    run()
