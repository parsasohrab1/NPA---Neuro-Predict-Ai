"""Run against the loopback clinician container. Browser fixtures contain no real records."""
import os
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright


def exercise(browser, width):
    page = browser.new_page(viewport={"width": width, "height": 840})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    mode = {"role": "viewer", "case": "ok"}

    def serve(route):
        req = route.request
        url = urlsplit(req.url)
        key = url.path.split("/")[-1]
        if key == "login":
            assert req.method == "POST"
            assert parse_qs(req.post_data)["username"] == ["synthetic"]
            return route.fulfill(json={"access_token": "fixture-only"})
        assert req.headers.get("authorization") == "Bearer fixture-only"
        assert req.method == "GET"
        if key == "me":
            return route.fulfill(json={"role": mode["role"], "full_name": "پزشک آزمایشی"})
        if key == "patients":
            skip = int(parse_qs(url.query)["skip"][0])
            return route.fulfill(json=[
                {"id": i, "patient_id": f"NPA-{i}", "first_name": "نمونه", "last_name": str(i)}
                for i in range(skip+1, 14)
            ])
        assert key == "predictions"
        pid = int(parse_qs(url.query)["patient_id"][0])
        if mode["case"] == "expired":
            return route.fulfill(status=401, json={})
        if pid == 2:
            return route.fulfill(json=[])
        return route.fulfill(json=[{
            "patient_id": pid if mode["case"] == "ok" else 999,
            "created_at": "2026-01-01T10:00:00Z", "disease_type": "both",
            "model_name": "research-model", "model_version": "v1",
            "alzheimer_prediction": {"risk_score": 0, "confidence": 0.9},
        }])

    page.route("**/api/v1/**", serve)
    page.goto(os.getenv("CLINIC_URL", "http://127.0.0.1:3080/"))

    def login():
        page.locator("[name=username]").fill("synthetic")
        page.locator("[name=password]").fill("fixture")
        page.locator("#login button").click()

    login()
    expect(page.locator("#error")).to_contain_text("دسترسی")
    mode["role"] = "doctor"
    login()
    expect(page.locator("#list button")).to_have_count(12)
    page.locator("#next").click()
    expect(page.locator("#list button")).to_have_count(1)
    page.locator("#prev").click()
    expect(page.locator("#list button")).to_have_count(12)
    page.locator("#search").fill("NPA-2")
    page.locator("#list button").click()
    expect(page.locator("#results")).to_contain_text("هیچ نتیجه")
    page.locator("#search").fill("")
    page.locator("#list button").first.click()
    expect(page.locator("meter")).to_have_attribute("value", "0")
    expect(page.locator("#results")).to_contain_text("نتیجه کامل")
    expect(page.locator(".entry .warning")).to_be_visible()
    expect(page.locator(".entry .warning")).to_contain_text("مدل اعتبارسنجی نشده")
    expect(page.locator(".entry")).not_to_contain_text("اطمینان مدل")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert page.evaluate("localStorage.length + sessionStorage.length") == 0
    mode["case"] = "mismatch"
    page.locator("#list button").nth(2).click()
    expect(page.locator("#results")).to_contain_text("ممکن نشد")
    expect(page.locator("meter")).to_have_count(0)
    mode["case"] = "ok"
    page.locator("#more").click()
    expect(page.locator("meter")).to_have_count(1)
    page.locator("#exit").click()
    expect(page.locator("#workspace")).to_be_hidden()
    assert "NPA-" not in page.locator("body").text_content()
    login()
    mode["case"] = "expired"
    page.locator("#list button").first.click()
    expect(page.locator("#error")).to_contain_text("منقضی")
    assert "NPA-" not in page.locator("body").text_content()
    assert not errors, errors
    page.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        for size in (390, 1366):
            exercise(browser, size)
            print(f"Clinical review passed at {size}px")
        browser.close()
