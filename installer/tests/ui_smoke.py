"""Exercise the built Svelte UI against a local IPC fixture. No installer or agent runs."""

from pathlib import Path

from playwright.sync_api import Error, expect, sync_playwright

DIST = Path(__file__).resolve().parents[1] / "dist"
FIXTURE = """
window.requests = [];
window.snapshot = {
  version: "0.8.0-dev.4", platform: "aarch64-apple-darwin", payloadReady: true,
  runtimePath: "/Users/demo/Library/Application Support/Persona Swarm/runtimes",
  runtimeBytes: 95750000, skillBytes: 2400000,
  agents: [
    ["codex", "Codex", "agents", true, "available"],
    ["claude-code", "Claude Code", "claude", true, "available"],
    ["cursor", "Cursor", "cursor", false, "conflict"]
  ].map(([id, name, dir, detected, state]) => ({
    id, name, detected, state, path: "/Users/demo/." + dir + "/skills/persona-swarm",
    version: null, python: null, bundled: false, canRollback: false
  }))
};
window.__TAURI_INTERNALS__ = {
  async invoke(name, args) {
    // Stand in for the native file across reloads, independent of legacy localStorage.
    if (name === "load_language") {
      return { language: sessionStorage.getItem("nativeLanguage"), session: 17 };
    }
    if (name === "save_language") {
      if (args.session !== 17 || !Number.isInteger(args.revision)) throw Error("Bad save order");
      if (window.failLanguageSave) throw Error("Language file is read-only");
      sessionStorage.setItem("nativeLanguage", args.language);
      if (window.delayLanguageSave) {
        window.delayLanguageSave = false;
        await new Promise(resolve => { window.ackLanguageSave = resolve; });
      }
      return null;
    }
    window.requests.push({name, args});
    if (name === "open_link") return;
    if (name === "diagnose") return JSON.stringify({ok:true, python:"/example/python"});
    if (name === "status" && window.recoveryPaused) {
      throw {kind: "recovery", detail: "Check pending.json"};
    }
    if (name === "status") return structuredClone(window.snapshot);
    if (!["install", "rollback", "uninstall"].includes(name)) throw Error(name);
    if (name === "install" && args.python === window.incompletePython) {
      throw {
        kind: "python",
        detail: 'Python checks failed: ["Install PyYAML==6.0.5 in the selected virtual environment."]',
        packages: ["PyYAML==6.0.5", "jsonschema==4.26.0"]
      };
    }
    for (const agent of snapshot.agents.filter(agent => args.agents.includes(agent.id))) {
      agent.canRollback = name === "install" && agent.state === "managed";
      agent.state = name === "uninstall" ? "available" : "managed";
      agent.version = snapshot.version;
      agent.bundled = !args.python;
      agent.python = args.python ?? snapshot.runtimePath + "/python/bin/python";
    }
    return structuredClone(window.snapshot);
  }
};
"""


def check_language(page):
    def select(lang):
        page.get_by_role("button", name=lang.upper(), exact=True).click()

    def active(lang):
        expect(page.locator("html")).to_have_attribute("lang", lang)
        expect(page.locator(f'button[lang="{lang}"]')).to_have_attribute("aria-pressed", "true")

    def saved(lang):
        page.wait_for_function("lang => sessionStorage.nativeLanguage === lang", arg=lang)

    active("en")
    page.evaluate("localStorage.setItem('persona-swarm:manager-language', 'th')")
    page.reload()
    active("th")
    for lang, stale in [("en", "th"), ("th", "en")]:
        select(lang)
        saved(lang)
        page.evaluate("v => localStorage.setItem('persona-swarm:manager-language', v)", stale)
        page.reload()
        active(lang)

    # The first write finishes before its acknowledgement reaches the frontend.
    page.evaluate("window.delayLanguageSave = true")
    select("en")
    page.wait_for_function("typeof window.ackLanguageSave === 'function'")
    select("th")
    page.evaluate("window.ackLanguageSave()")
    saved("th")
    active("th")
    page.reload()
    active("th")

    warning = page.locator("[data-language-warning]")
    page.evaluate("window.failLanguageSave = true")
    select("en")
    active("en")
    expect(warning).to_be_visible()
    saved("th")
    page.evaluate("window.failLanguageSave = false")
    select("th")
    expect(warning).to_be_hidden()
    select("en")
    saved("en")
    page.reload()
    active("en")


def smoke():
    files = {f.relative_to(DIST).as_posix(): f for f in DIST.rglob("*") if f.is_file()}
    assert "index.html" in files, "Build with pnpm run build before this check."
    with sync_playwright() as playwright:
        try:
            browser = playwright.chromium.launch()
        except Error as exc:
            if "Executable doesn't exist" not in str(exc):
                raise
            browser = playwright.chromium.launch(channel="chrome")
        page = browser.new_page(
            locale="en-US", offline=True, viewport={"width": 1080, "height": 790}
        )
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.route(
            "https://manager.test/**",
            lambda route: route.fulfill(path=files[route.request.url.split("/", 3)[3]]),
        )
        page.add_init_script(FIXTURE)
        page.set_default_timeout(4000)
        page.goto("https://manager.test/index.html")

        def button(name):
            return page.get_by_role("button", name=name, exact=True)

        check_language(page)
        agents = page.locator(".agent input")
        doctor = page.get_by_text("$persona-swarm doctor", exact=False).first
        review = button("Review installation")
        expect(agents).to_have_count(3)
        expect(page.locator(".agent input:checked")).to_have_count(0)
        expect(review).to_be_disabled()
        expect(agents.last).to_be_disabled()
        expect(doctor).to_be_visible()
        page.evaluate("document.fonts.ready")
        button("TH").click()
        page.set_viewport_size({"width": 840, "height": 640})
        expect(page.locator("html")).to_have_attribute("lang", "th")
        expect(doctor).to_be_visible()
        assert page.evaluate(
            "document.querySelector('main').scrollWidth <= document.querySelector('main').clientWidth"
        )
        button("EN").click()
        for view in ["Manage skills", "Diagnostics", "Installation"]:
            button(view).click()
            expect(doctor).to_be_visible()
        agents.first.check()
        expect(review).to_be_enabled()
        button("Refresh").click()
        expect(page.locator(".agent input:checked")).to_have_count(0)
        expect(review).to_be_disabled()
        agents.first.check()
        agents.nth(1).check()
        page.get_by_text("Existing Python", exact=True).click()
        page.locator("input[type=text]").fill("python")
        expect(review).to_be_disabled()
        path = "/Users/demo/โครงการ A/venv/bin/python"
        page.locator("input[type=text]").fill(path)
        review.click()
        expect(page.locator("dialog[open]")).to_contain_text(path)
        expect(button("Install")).to_be_disabled()
        page.keyboard.press("Escape")
        assert page.evaluate("requests.every(r => r.name === 'status')")

        # Failed external Python must allow a reviewed retry, never a silent install.
        page.evaluate("path => { window.incompletePython = path }", path)
        review.click()
        page.locator("dialog[open] input[type=checkbox]").check()
        button("Install").click()
        alert = page.get_by_role("alert")
        packages = alert.get_by_role("listitem")
        for language, action in [("TH", "ใช้ Python ที่ให้มาด้วย"), ("EN", "Use bundled Python")]:
            button(language).click()
            expect(alert.get_by_role("button", name=action, exact=True)).to_be_visible()
            expect(packages).to_have_text(["PyYAML==6.0.5", "jsonschema==4.26.0"])
            expect(alert.locator("details")).to_contain_text("Python checks failed")
            expect(alert.locator("details[open]")).to_have_count(0)
        button("Use bundled Python").click()
        expect(alert).to_have_count(0)
        expect(page.get_by_role("radio", name="Bundled Python")).to_be_checked()
        expect(agents.first).to_be_checked()
        expect(agents.nth(1)).to_be_checked()
        expect(agents.last).to_be_disabled()
        assert page.evaluate("requests.filter(r => r.name === 'install').length") == 1
        page.evaluate("delete window.incompletePython")
        review.click()
        button("Install").click()
        expect(page.get_by_text("Installation complete.", exact=False)).to_be_visible()
        assert page.evaluate("requests.at(-1).args") == {
            "agents": ["codex", "claude-code"],
            "python": None,
        }
        button("Diagnostics").click()
        expect(doctor).to_be_visible()
        button("Run diagnostics").click()
        expect(page.get_by_text("Local checks passed")).to_be_visible()
        button("Manage skills").click()
        expect(doctor).to_be_visible()
        agents.first.check()
        expect(button("Restore")).to_be_disabled()
        button("Remove").click()
        button("Keep my installations").click()
        assert page.evaluate("requests.at(-1).name") == "diagnose"
        button("Installation").click()
        agents.first.check()
        page.get_by_text("Existing Python", exact=True).click()
        page.locator("input[type=text]").fill(path)
        review.click()
        page.locator("dialog[open] input[type=checkbox]").check()
        button("Install").click()
        expect(page.get_by_text("Installation complete.", exact=False)).to_be_visible()
        assert page.evaluate("requests.at(-1).args") == {"agents": ["codex"], "python": path}
        for action, command, message in [
            ("Restore", "rollback", "Restore complete."),
            ("Remove", "uninstall", "Removal complete."),
        ]:
            agents.first.check()
            button(action).click()
            page.get_by_role("dialog").get_by_role("button", name=action, exact=True).click()
            expect(page.get_by_text(message, exact=False)).to_be_visible()
            assert page.evaluate("requests.at(-1)") == {
                "name": command,
                "args": {"agents": ["codex"]},
            }
        page.evaluate("snapshot.platform = 'x86_64-pc-windows-msvc'")
        page.evaluate("snapshot.agents[1].state = 'modified'")
        button("Installation").click()
        button("Refresh").click()
        expect(page.locator(".agent input:checked")).to_have_count(0)
        expect(agents.nth(1)).to_be_disabled()
        expect(agents.last).to_be_disabled()
        expect(doctor).to_be_visible()
        agents.first.check()
        page.get_by_text("Existing Python", exact=True).click()
        executable = page.locator("input[type=text]")
        executable.fill(path)
        expect(executable).to_have_attribute("aria-invalid", "true")
        expect(review).to_be_disabled()
        windows_path = r"C:\Users\demo\โครงการ A\venv\Scripts\python.exe"
        executable.fill(r"C:\Users\demo\venv\..\Python\python.exe")
        expect(executable).to_have_attribute("aria-invalid", "true")
        expect(review).to_be_disabled()
        executable.fill(windows_path)
        expect(review).to_be_enabled()
        review.click()
        expect(page.locator("dialog[open]")).to_contain_text(windows_path)
        page.keyboard.press("Escape")
        page.evaluate("snapshot.payloadReady = false")
        button("Refresh").click()
        expect(page.locator("[role=alert]")).to_be_visible()
        agents.first.check()
        expect(review).to_be_disabled()
        page.evaluate("window.recoveryPaused = true")
        button("Refresh").click()
        expect(page.get_by_role("alert")).to_contain_text("Recovery paused")
        button("TH").click()
        expect(page.get_by_role("alert")).to_contain_text("หยุดการกู้คืน")
        page.evaluate("window.recoveryPaused = false; snapshot.recovered = true")
        button("ลองอีกครั้ง").click()
        notice = page.locator("[data-recovered]")
        expect(notice).to_contain_text("กู้คืนการติดตั้ง")
        button("EN").click()
        expect(notice).to_contain_text("Manager recovered")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    smoke()
