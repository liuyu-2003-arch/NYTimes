"""Temporary diagnostics for the NYTimes scraper (deleted after use)."""
import sys
import time
import traceback

import requests


def timed(label, fn):
    start = time.time()
    try:
        result = fn()
        print(f"[DIAG] {label}: OK in {time.time() - start:.1f}s -> {result}", flush=True)
    except Exception as e:
        print(f"[DIAG] {label}: FAILED in {time.time() - start:.1f}s -> {type(e).__name__}: {str(e)[:300]}", flush=True)


def requests_test(ua, label, url="https://cn.nytimes.com/zh-hant/"):
    def run():
        r = requests.get(url, headers={"User-Agent": ua, "Accept-Language": "zh-TW,zh;q=0.9"}, timeout=(15, 40))
        return f"status={r.status_code} bytes={len(r.content)} encoding={r.encoding} links={r.text.count('<a ')}"
    timed(label, run)


def selenium_test(label, url, args=None, extra=None, timeout=45):
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.chrome.service import Service
    import shutil

    def run():
        o = Options()
        for a in (args if args is not None else ["--headless", "--no-sandbox", "--disable-dev-shm-usage", "--log-level=3"]):
            o.add_argument(a)
        if extra:
            extra(o)
        path = shutil.which("chromedriver")
        print(f"[DIAG] {label}: driver={path}", flush=True)
        d = webdriver.Chrome(service=Service(path), options=o) if path else webdriver.Chrome(options=o)
        try:
            d.set_page_load_timeout(timeout)
            d.get(url)
            state = d.execute_script("return document.readyState")
            src = d.page_source
            return f"readyState={state} title={d.title[:60]!r} html_len={len(src)} links={src.count('<a ')}"
        finally:
            try:
                d.quit()
            except Exception:
                pass
    timed(label, run)


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("all", "requests"):
        requests_test("curl/8.5.0", "requests home default-ish UA")
        requests_test(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36",
            "requests home old Chrome UA",
        )
        requests_test(
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36",
            "requests home Chrome 159 UA",
        )
        requests_test("curl/8.5.0", "requests example.com", "https://example.com/")
        requests_test("curl/8.5.0", "requests www.nytimes.com", "https://www.nytimes.com/")
    if which in ("all", "selenium"):
        selenium_test("selenium data URL", "data:text/html,<h1>hi</h1>")
        selenium_test("selenium example.com", "https://example.com/", timeout=30)
        selenium_test("selenium cn.nytimes home (current args)", "https://cn.nytimes.com/zh-hant/", timeout=45)
        selenium_test(
            "selenium cn.nytimes home (chrome159 UA + eager)",
            "https://cn.nytimes.com/zh-hant/",
            args=[
                "--headless=new", "--no-sandbox", "--disable-dev-shm-usage", "--log-level=3",
                "user-agent=Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36",
                "--disable-blink-features=AutomationControlled",
            ],
            extra=lambda o: setattr(o, "page_load_strategy", "eager"),
            timeout=45,
        )
