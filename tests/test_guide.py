"""Exercise the staged public manual without a server or network access."""

import runpy

from conftest import REPO
from playwright.sync_api import Error, expect, sync_playwright


def test_account_commands_disable_bytecode():
    for path in (
        "README.md",
        "docs/installation.md",
        "docs/platforms/codex.md",
        "docs/troubleshooting.md",
    ):
        lines = (REPO / path).read_text(encoding="utf8").splitlines()
        commands = [
            line
            for line in lines
            if line.startswith(("python ", "python3.11 ", "py -3.11 "))
            and ('"$HOME/' in line or '"$SKILL/' in line or '"$CLI"' in line or '"$Skill/' in line)
        ]
        assert commands, path
        for line in commands:
            assert ' -BEs -X utf8 "' in line, (path, line)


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
        expect(links).to_have_count(13)
        routes = [link.get_attribute("href") for link in links.all()]
        assert routes[:6] == ["#overview", "#cases", "#install", "#manager", "#project", "#demo"]
        assert len(set(routes)) == len(routes)
        page.locator(".copy").first.click()
        install = "npx skills add Dhanabhon/persona-swarm --skill persona-swarm -g -a codex"
        assert page.evaluate("window.copied") == install
        page.locator(".copy").nth(1).click()
        assert page.evaluate("window.copied") == "$persona-swarm init"
        heading = page.locator("main h1")
        page.locator("main a[href='#manager']").first.click()
        expect(heading).to_have_text("Persona Swarm Manager")
        expect(page.locator(".notice").first).to_contain_text("ไม่มีลายเซ็นดิจิทัล")
        page.locator("#search").click()
        page.locator("#query").fill("Persona Swarm Manager")
        expect(page.locator("#results a").first).to_have_attribute("href", "#manager")
        page.locator("#query").fill("Why Python?")
        page.locator("#query").press("Enter")
        expect(page.locator("h2").first).to_have_text("ทำไมต้องใช้ Python?")
        assert page.url.endswith("#manager/1")
        page.locator("[data-lang=en]").click()
        expect(page.locator("h2").first).to_have_text("Why Python?")
        assert page.url.endswith("#manager/1")
        page.locator("[data-lang=th]").click()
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
        expect(heading).to_have_text("Global installation")
        expect(page.locator("pre code").first).to_be_visible()
        expect(page.locator(".copy").first).to_be_visible()
        page.locator("#search").click()
        page.locator("#query").fill("วัดผลหลังปรับปรุง")
        page.locator("#query").press("Enter")
        expect(heading).to_contain_text("Measuring impact")
        assert page.url.endswith("#impact")

        for lang in ("th", "en"):
            page.goto(f"{index}?lang={lang}#first-run/2")
            expect(page.locator("nav a[aria-current=page]")).to_have_attribute("href", "#demo")
            assert page.url.endswith("#demo/2")
            for route in routes:
                page.goto(f"{index}?lang={lang}{route}")
                expect(page.locator("html")).to_have_attribute("lang", lang)
                current = page.locator("nav a[aria-current=page]")
                expect(current).to_have_attribute("href", route)
                expect(heading).to_be_visible()
                if route == "#manager":
                    expect(heading).to_have_text("Persona Swarm Manager")
                    release = "https://github.com/Dhanabhon/persona-swarm/releases/tag/v0.8.0"
                    expect(page.locator(f"article a[href='{release}']")).to_be_visible()
                    expect(current).to_contain_text("v0.8.0")
                    expect(page.locator("footer small")).to_have_text("Manager · v0.8.0")
                    expect(page.locator("article")).not_to_contain_text("v0.8.0-dev")
                    notice = page.locator(".notice").first
                    expect(notice).to_contain_text("ไม่มีลายเซ็นดิจิทัล" if lang == "th" else "unsigned")
                    expect(notice).to_contain_text(
                        "notarization" if lang == "th" else "not notarized"
                    )
                    for term in (
                        "v0.8.0",
                        "aarch64.dmg",
                        "x64.dmg",
                        "x64-setup.exe",
                        "amd64.deb",
                        "amd64.AppImage",
                        "SHA256SUMS",
                        "shasum -a 256",
                        "Get-FileHash",
                        "sha256sum",
                        "หากไม่ตรงให้หยุด" if lang == "th" else "Stop if they differ",
                        "macOS 13.3+",
                        "Safari 16.4",
                        "WebView2",
                        "WebKitGTK 4.1",
                        ".venv/bin/python",
                        "สำเนาสำรองแยกตาม Agent" if lang == "th" else "backup version",
                        "Python ภายนอกทุกพาธ" if lang == "th" else "every external Python",
                        "ลบไฟล์ยังไม่ครบ" if lang == "th" else "Cleanup paused",
                        "Windows",
                        "Linux",
                        "manager.state",
                        "bytecode-backups",
                        "-BEs -X utf8",
                        "pending.json",
                        "inventory.json",
                        "หากแอปปิดกลางคัน" if lang == "th" else "If an update was interrupted",
                        "พาธหรือลิงก์" if lang == "th" else "path or link",
                        "สร้าง venv" if lang == "th" else "create the venv",
                        "manager-runtime.json",
                        "$persona-swarm doctor",
                        "ไม่เลือกไว้ล่วงหน้า" if lang == "th" else "unchecked",
                        "ภาษาของรายงาน" if lang == "th" else "report language",
                        "เฉพาะครั้งนี้" if lang == "th" else "only to this session",
                    ):
                        expect(page.locator("article")).to_contain_text(term)
                    for agent in ("agents", "claude", "cursor"):
                        expect(page.locator("article")).to_contain_text(
                            f"~/.{agent}/skills/persona-swarm"
                        )
                    expect(page.locator("article a[href='#project/1']")).to_be_visible()
                    expect(page.locator("article a[href='#install/3']")).to_be_visible()
                    expect(page.locator("article h2")).to_have_count(4)
                    expect(page.locator("footer a.next")).to_have_attribute("href", "#project")
                    expect(page.locator("article a.related[href='#manager/2']")).to_be_visible()
                elif route != "#overview":
                    expect(heading).to_have_text(current.text_content())
                code = page.locator("main pre code").all_text_contents()
                assert ("git clone " in "\n".join(code)) == (route == "#demo")
                if route in ("#overview", "#install"):
                    assert code[0] == install
                    expect(page.locator("main a[href='#manager']").first).to_be_visible()
                if route == "#install":
                    expect(page.locator("footer a.next")).to_have_attribute("href", "#project")
                if route == "#project":
                    assert code[0] == "$persona-swarm doctor"
                    manual = page.locator("details pre code")
                    expect(manual).to_have_count(2)
                    expect(manual.first).to_be_hidden()
                    page.locator("summary").click()
                    expect(manual.first).to_be_visible()
                    for setup in manual.all_text_contents():
                        assert "$HOME/.agents/skills/persona-swarm/scripts" in setup
                        assert 'setup_runtime.py" --project .' in setup
                        assert 'doctor.py" --project .' in setup
                    assert "$persona-swarm init" in code
                    quick = f"$persona-swarm quick --evidence .persona-swarm/evidence/A.md --language {lang}"
                    assert quick in code and quick + " --preview" in code
                    assert not any(
                        "skills add" in prompt or "install.py" in prompt for prompt in code
                    )
                if route == "#help":
                    expect(page.locator('h2[id="help/6"]')).to_contain_text("Manager")
                    for term in ("pending.json", "inventory.json", "install-*", "previous"):
                        expect(page.locator("article")).to_contain_text(term)
                if route in ("#project", "#help"):
                    lines = [
                        line
                        for snippet in code
                        for line in snippet.splitlines()
                        if any(
                            script in line
                            for script in ("setup_runtime.py", "doctor.py", "swarm.py")
                        )
                    ]
                    assert len(lines) == {"#project": 4, "#help": 2}[route]
                    for line in lines:
                        assert " -BEs -X utf8 " in line, (lang, route, line)
                if route == "#cases":
                    expect(page.locator(".picker a")).to_have_count(6)
                    expect(page.locator("dl")).to_have_count(6)
                    assert len(code) == 6 and all("--preview" in prompt for prompt in code)
                    page.locator(".picker a").nth(1).click()
                    expect(page.locator("h2").nth(1)).to_be_in_viewport()
                    assert page.url.endswith("#cases/2")
                for link in page.locator("main a[href^='#']").all():
                    assert link.get_attribute("href").split("/")[0] in routes
                page.wait_for_function("Array.from(document.images).every(img => img.naturalWidth)")
                page.evaluate("document.fonts.ready")
                for size in (desktop, mobile):
                    page.set_viewport_size(size)
                    if route == "#manager":
                        title_size = "28px" if size == mobile else "32px"
                        expect(heading).to_have_css("font-size", title_size)
                        expect(page.locator("article")).to_have_css("font-size", "16px")
                        expect(current).to_have_css("font-size", "15px")
                        expect(page.locator("pre code").first).to_have_css("font-size", "14px")
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (
                        lang,
                        route,
                        size,
                    )
        assert not errors
        browser.close()
