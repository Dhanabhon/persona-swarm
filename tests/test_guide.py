"""Exercise the staged public manual without a server or network access."""

import runpy

from conftest import REPO
from playwright.sync_api import Error, expect, sync_playwright


def test_bilingual_guide_offline(tmp_path):
    runpy.run_path(str(REPO / "tools/build_guide.py"))["build"](tmp_path)
    index = (tmp_path / "index.html").as_uri()
    desktop = {"width": 1280, "height": 850}
    mobile = {"width": 320, "height": 760}
    with sync_playwright() as playwright:
        try:
            browser = playwright.chromium.launch()
        except Error as exc:
            if "Executable doesn't exist" not in str(exc):
                raise
            browser = playwright.chromium.launch(channel="chrome")
        page = browser.new_page(offline=True, reduced_motion="reduce", viewport=desktop)
        page.set_default_timeout(4500)
        page.add_init_script(
            "Object.defineProperty(navigator, 'clipboard', "
            "{value: {writeText: async text => window.copied = text}})"
        )
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(f"{index}?lang=th#overview")
        expect(page.locator(".hero")).to_be_visible()
        links = page.locator("aside nav a")
        expect(links).to_have_count(10)
        routes = [link.get_attribute("href") for link in links.all()]
        assert len(set(routes)) == 10
        page.locator(".copy").first.click()
        assert page.evaluate("window.copied").startswith("npx skills add ")
        page.locator(".copy").nth(1).click()
        assert page.evaluate("window.copied") == "$persona-swarm init"
        heading = page.locator("main h1")
        page.locator("aside nav a[href='#retest']").click()
        expect(heading).to_contain_text("ทดสอบซ้ำ")
        page.locator("[data-lang=en]").click()
        expect(heading).to_contain_text("Retesting")
        assert page.url.endswith("#retest")
        page.goto(index)
        expect(page.locator("html")).to_have_attribute("lang", "en")

        page.set_viewport_size(mobile)
        page.locator("#menu").click()
        expect(page.locator("#drawer")).to_be_visible()
        page.locator("#drawer a[href='#install']").click()
        expect(page.locator("#drawer")).to_be_hidden()
        expect(heading).to_have_text("Installation")
        expect(page.locator("pre code").first).to_be_visible()
        expect(page.locator(".copy").first).to_be_visible()
        page.locator("#search").click()
        page.locator("#query").fill("วัดผลหลังปรับปรุง")
        page.locator("#query").press("Enter")
        expect(heading).to_contain_text("Measuring impact")
        assert page.url.endswith("#impact")

        for lang in ("th", "en"):
            for route in routes:
                page.goto(f"{index}?lang={lang}{route}")
                expect(page.locator("html")).to_have_attribute("lang", lang)
                current = page.locator("nav a[aria-current=page]")
                expect(current).to_have_attribute("href", route)
                expect(heading).to_be_visible()
                if route != "#overview":
                    expect(heading).to_have_text(current.text_content())
                for link in page.locator("main a[href^='#']").all():
                    assert link.get_attribute("href").split("/")[0] in routes
                page.wait_for_function("Array.from(document.images).every(img => img.naturalWidth)")
                page.evaluate("document.fonts.ready")
                for size in (desktop, mobile):
                    page.set_viewport_size(size)
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (
                        lang,
                        route,
                        size,
                    )
        assert not errors
        browser.close()
