#!/usr/bin/env python3
"""Harvest full Sky Sports live-blog transcripts for the mapped fixtures.

Sky renders its live blog client-side and only ever ships the last ten posts in
the page's schema.org block, with no server-side pagination (?page/?post are
ignored). So the full transcript needs a real browser: load the page, dismiss
the consent banner with essential cookies only, click "Load More" until it is
exhausted, then read the rendered posts.

One JSON file per fixture under data/raw/liveblogs/sky/, so a re-run resumes
rather than refetching. Step 17 parses these into narration rows.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path


from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
OUT = ROOT / "data" / "raw" / "liveblogs" / "sky"

URL = "https://www.skysports.com/football/x/live/{sky_id}"
MAX_LOAD_MORE = 60  # ~20 posts per click; longest blogs run a few hundred

# Sky's own post wrapper. Playwright's normal click times out here — the button
# sits under a sticky overlay — so the expansion uses an in-page click instead.
POST_SEL = ".ncpost-container"

CLICK_JS = """
() => {
  const b = [...document.querySelectorAll('button')]
    .find(x => (x.innerText || '').trim() === 'Load More');
  if (!b) return false;
  b.click();
  return true;
}
"""

POST_JS = """
(sel) => [...document.querySelectorAll(sel)].map(el => {
  const t = el.querySelector('time');
  const a = el.querySelector('a[href*="#"]');
  return {
    post_id: a ? (a.getAttribute('href') || '').split('#')[1] || null : null,
    time_attr: t ? (t.getAttribute('datetime') || t.innerText) : null,
    text: (el.innerText || '').trim(),
  };
}).filter(p => p.text.length > 15);
"""


def expand_all(page) -> tuple[int, int]:
    """Click Load More until the post count stops growing."""
    clicks = 0
    seen = page.locator(POST_SEL).count()
    for _ in range(MAX_LOAD_MORE):
        if not page.evaluate(CLICK_JS):
            break
        page.wait_for_timeout(1200)
        now = page.locator(POST_SEL).count()
        clicks += 1
        if now <= seen:
            break
        seen = now
    return clicks, seen


def main() -> None:
    path = PROC / "sky_match_ids.csv"
    if not path.exists():
        sys.exit("run step 15 first (sky_match_ids.csv missing)")
    with path.open(encoding="utf-8") as f:
        fixtures = list(csv.DictReader(f))

    OUT.mkdir(parents=True, exist_ok=True)
    todo = [fx for fx in fixtures if not (OUT / f"{fx['event_id']}.json").exists()]
    print(f"{len(fixtures)} fixtures mapped, {len(todo)} to fetch")

    done = failed = 0
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(
            viewport={"width": 1280, "height": 2000},
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
            ),
        )
        for i, fx in enumerate(todo, 1):
            page = ctx.new_page()
            try:
                page.goto(
                    URL.format(sky_id=fx["sky_id"]),
                    wait_until="domcontentloaded",
                    timeout=45_000,
                )
                page.wait_for_timeout(1800)
                clicks, _ = expand_all(page)
                posts = page.evaluate(POST_JS, POST_SEL)
                (OUT / f"{fx['event_id']}.json").write_text(
                    json.dumps(
                        {
                            "event_id": fx["event_id"],
                            "sky_id": fx["sky_id"],
                            "match": fx["match"],
                            "date": fx["date"],
                            "stage": fx["stage"],
                            "load_more_clicks": clicks,
                            "posts": posts,
                        },
                        ensure_ascii=False,
                    ),
                    encoding="utf-8",
                )
                done += 1
                print(
                    f"[{i}/{len(todo)}] {fx['match'][:34]:34s} "
                    f"clicks={clicks:2d} posts={len(posts)}"
                )
            except Exception as e:
                failed += 1
                print(f"[{i}/{len(todo)}] {fx['match'][:34]:34s} FAILED: {e}")
            finally:
                page.close()
        browser.close()

    print(f"\ndone: {done} harvested, {failed} failed → {OUT}")


if __name__ == "__main__":
    main()
