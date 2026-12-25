"""Exercise the built Svelte UI against a local IPC fixture. No installer or agent runs."""

from pathlib import Path

from playwright.sync_api import Error, expect, sync_playwright

DIST = Path(__file__).resolve().parents[1] / "dist"
FIXTURE = """
window.requests = [];
window.snapshot = {
  version: "0.8.0-dev.1", platform: "aarch64-apple-darwin", payloadReady: true,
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
    window.requests.push({name, args});
    if (name === "open_link") return;
    if (name === "diagnose") return JSON.stringify({ok:true, python:"/example/python"});
    if (name === "status") return structuredClone(window.snapshot);
    if (!["install", "rollback", "uninstall"].includes(name)) throw Error(name);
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
        button = lambda name: page.get_by_role("button", name=name, exact=True)
        expect(button("Review installation")).to_be_enabled()
        expect(page.locator(".agent input").last).to_be_disabled()
        page.evaluate("document.fonts.ready")
        button("TH").click()
        page.set_viewport_size({"width": 840, "height": 640})
        expect(page.locator("html")).to_have_attribute("lang", "th")
        assert page.evaluate(
            "document.querySelector('main').scrollWidth <= document.querySelector('main').clientWidth"
        )
        button("EN").click()
        page.get_by_text("Existing Python", exact=True).click()
        page.locator("input[type=text]").fill("python")
        expect(button("Review installation")).to_be_disabled()
        path = "/Users/demo/โครงการ A/venv/bin/python"
        page.locator("input[type=text]").fill(path)
        button("Review installation").click()
        expect(page.locator("dialog[open]")).to_contain_text(path)
        expect(button("Install")).to_be_disabled()
        page.keyboard.press("Escape")
        assert page.evaluate("requests.map(r => r.name)") == ["status"]
        page.get_by_text("Bundled Python", exact=True).click()
        button("Review installation").click()
        button("Install").click()
        expect(page.get_by_text("Installation complete.", exact=False)).to_be_visible()
        assert page.evaluate("requests.at(-1).args") == {
            "agents": ["codex", "claude-code"],
            "python": None,
        }
        button("Diagnostics").click()
        button("Run diagnostics").click()
        expect(page.get_by_text("Local checks passed")).to_be_visible()
        button("Manage skills").click()
        page.locator(".agent input").first.check()
        expect(button("Restore")).to_be_disabled()
        button("Remove").click()
        button("Keep my installations").click()
        assert page.evaluate("requests.at(-1).name") == "diagnose"
        button("Installation").click()
        page.locator(".agent input").first.check()
        page.get_by_text("Existing Python", exact=True).click()
        page.locator("input[type=text]").fill(path)
        button("Review installation").click()
        page.locator("dialog[open] input[type=checkbox]").check()
        button("Install").click()
        expect(page.get_by_text("Installation complete.", exact=False)).to_be_visible()
        assert page.evaluate("requests.at(-1).args") == {"agents": ["codex"], "python": path}
        for action, command, message in [
            ("Restore", "rollback", "Restore complete."),
            ("Remove", "uninstall", "Removal complete."),
        ]:
            page.locator(".agent input").first.check()
            button(action).click()
            page.get_by_role("dialog").get_by_role("button", name=action, exact=True).click()
            expect(page.get_by_text(message, exact=False)).to_be_visible()
            assert page.evaluate("requests.at(-1)") == {
                "name": command,
                "args": {"agents": ["codex"]},
            }
        page.evaluate("snapshot.platform = 'x86_64-pc-windows-msvc'")
        button("Installation").click()
        button("Refresh").click()
        page.get_by_text("Existing Python", exact=True).click()
        executable = page.locator("input[type=text]")
        executable.fill(path)
        expect(executable).to_have_attribute("aria-invalid", "true")
        expect(button("Review installation")).to_be_disabled()
        windows_path = r"C:\Users\demo\โครงการ A\venv\Scripts\python.exe"
        executable.fill(windows_path)
        expect(button("Review installation")).to_be_enabled()
        button("Review installation").click()
        expect(page.locator("dialog[open]")).to_contain_text(windows_path)
        page.keyboard.press("Escape")
        page.evaluate("snapshot.payloadReady = false")
        button("Refresh").click()
        expect(page.locator("[role=alert]")).to_be_visible()
        page.locator(".agent input").first.check()
        expect(button("Review installation")).to_be_disabled()
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    smoke()
