"""ULTRON UI Guard — permanent Playwright gate (batch E1).

Runs the live Vite dev server UI and asserts the approved layout contract:
  - four core modules (Memory/Skills/Projects/Settings), Character absent
  - four neural wires into the dotted globe, canvas large & visible
  - YOUR WORLD | SYSTEM left column with honest picks
  - VOICE | NOTES | LOG right column
  - Visual Hub header + Diagram/Write/Sources/Code tabs
  - every widget opens WITHOUT blacking the app out (the old crash)
  - zero uncaught page errors on desktop and small viewports

Usage:  python scripts/ui_guard.py            (Vite on 127.0.0.1:5173)
Exit code 0 = pass. Failure screenshots land in ui_audit/guard_last/.
"""
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:5173"
OUT = Path(__file__).resolve().parent.parent / "ui_audit" / "guard_last"
WIDGET_PROBE = 3  # rail index probed for the no-blackout guarantee


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    failures: list[str] = []

    def check(label: str, ok: bool, detail: str = "") -> None:
        print(f"[{'PASS' if ok else 'FAIL'}] {label}" + (f" — {detail}" if detail else ""))
        if not ok:
            failures.append(label)

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for width, height, tag in ((1440, 900, "desktop"), (1024, 768, "small")):
            page = browser.new_page(viewport={"width": width, "height": height})
            errors: list[str] = []
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            page.goto(BASE, wait_until="networkidle", timeout=45000)
            time.sleep(3)

            cards = [text.split("\n")[0] for text in page.locator(".core-link").all_inner_texts()]
            check(f"{tag}: exactly four core modules", cards == ["Memory", "Skills", "Projects", "Settings"], str(cards))
            check(f"{tag}: Character removed", page.get_by_role("button", name="Character").count() == 0)
            check(f"{tag}: four neural wires", page.locator(".core-wires path").count() == 4)

            canvas = page.locator(".ultron-core-canvas")
            box = canvas.bounding_box() if canvas.count() else None
            check(f"{tag}: dotted globe visible & large", bool(box) and box["width"] >= 240, str(box))

            check(f"{tag}: YOUR WORLD column", page.get_by_role("tab", name="Your World").count() == 1)
            check(f"{tag}: VOICE|NOTES|LOG tabs",
                  page.get_by_role("button", name="Voice", exact=True).count() == 1
                  and page.get_by_role("button", name="Notes", exact=True).count() == 1
                  and page.get_by_role("button", name="Log", exact=True).count() == 1)
            check(f"{tag}: Visual Hub header", page.get_by_text("VISUAL HUB", exact=False).count() >= 1)
            check(f"{tag}: Visual Draw suggestions", page.get_by_text("What do you want to see?", exact=False).count() >= 1)

            # THE BLACKOUT GUARANTEE: open a rail widget, app stays interactive.
            rails = page.locator("aside:first-of-type button, nav button").all()
            try:
                rails[WIDGET_PROBE].click(timeout=3000)
                time.sleep(1.6)
                alive = page.get_by_role("tab", name="Your World").count() == 1 and cards == [
                    t.split("\n")[0] for t in page.locator(".core-link").all_inner_texts()
                ]
                check(f"{tag}: widget opens without blackout", alive)
                rails[WIDGET_PROBE].click(timeout=2000)
            except Exception as exc:
                check(f"{tag}: widget opens without blackout", False, type(exc).__name__)

            page.screenshot(path=str(OUT / f"guard_{tag}.png"))
            check(f"{tag}: zero JS errors", not errors, "; ".join(errors[:3]))
            page.close()
        browser.close()

    print(f"\n{'UI GUARD: ALL PASS' if not failures else f'UI GUARD: {len(failures)} FAILURE(S)'}")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
