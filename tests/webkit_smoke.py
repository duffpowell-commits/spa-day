"""Touch smoke for the frozen local room on WebKitGTK."""
import io

from PIL import Image
from playwright.sync_api import sync_playwright

from browser_room import matches, tap


def observe(page, source, target):
    for _ in range(40):
        frame = Image.open(io.BytesIO(page.screenshot(timeout=15000))).convert("RGB")
        if matches(frame, 175, 550, source) and matches(frame, 145, 505, target):
            return
        page.wait_for_timeout(500)
    raise AssertionError("WebKit avatar origin or destination mismatch")


with sync_playwright() as pw:
    browser = pw.webkit.launch()
    context = browser.new_context(viewport={"width": 405, "height": 720},
                                  device_scale_factor=1, is_mobile=True, has_touch=True)
    page = context.new_page()
    page.goto("http://127.0.0.1:9876")
    page.locator("#canvas").wait_for(state="visible")
    rose, rug, ocean = (230, 166, 171), (245, 229, 207), (163, 186, 217)
    observe(page, rose, rug)
    print("PASS WebKit drew the Rose avatar with an empty destination", flush=True)
    tap(page, 430, 748)
    tap(page, 145, 482)
    observe(page, rug, ocean)
    print("PASS WebKit touch selected Ocean and moved the avatar off its original spot", flush=True)
    browser.close()
