#!/usr/bin/env python3
"""Read each candidate post and code what the writer says about the incident.

The severity signal is the writer's own characterisation, so it has to be read,
not pattern-matched. A local model does the reading; the prompt names the
categories and leaves the judgement to the model rather than encoding rules like
"the word 'lucky' means a card was deserved" -- that kind of rule is what made
flag_severity fire only when a card had already been shown.

Two codings carry the project:
  * an uncarded Opta foul whose post says a card was warranted -> under-carding
  * a post describing a challenge with no Opta foul nearby     -> uncalled foul

Appends JSONL so a re-run resumes. Kill and restart freely.
"""

from __future__ import annotations

import csv
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ANA = ROOT / "data" / "analysis"
IN = ANA / "incident_candidates.csv"
OUTF = ANA / "incident_codes.jsonl"

MODEL = "mistral-small:24b"
API = "http://localhost:11434/api/generate"
WORKERS = 2     # 24B model on one machine; 4 thrashed and halved throughput

INSTRUCTION = """You are coding posts from football live-blogs for a study of refereeing decisions.

Read the post and describe what it says, using these fields:

is_incident: true if the post describes a specific challenge, foul, or refereeing
  decision. false for goals, substitutions, tactics, or general commentary.

kind: one of
  called_foul     a foul was given
  uncalled_foul   the writer indicates something should have been a foul and was not
  card_given      a card was shown
  card_not_given  a card decision the writer questions or notes was not given
  simulation      the writer suggests a player went down too easily or dived
  dissent         a player protests or is penalised for it
  other

offending_team: the team whose player committed the offence, or null if unclear.
offending_player: that player's name, or null.

severity: how the writer characterises the physical challenge —
  routine, hard, reckless, or unclear.

writer_card_view: what the WRITER conveys about the card decision —
  deserved_card      a card was warranted but not given
  correctly_no_card  no card was the right call
  harsh_card         a card that was given was too harsh
  no_view            the writer expresses no opinion about cards

Judge only from the writer's own words. Do not infer beyond what is written.
Return a single JSON object with exactly these keys."""


def classify(text: str, minute: str) -> dict | None:
    body = json.dumps(
        {
            "model": MODEL,
            "prompt": f"{INSTRUCTION}\n\nPOST (minute {minute or '?'}): {text[:900]}",
            "format": "json",
            "stream": False,
            "options": {"temperature": 0},
        }
    ).encode()
    req = urllib.request.Request(
        API, data=body, headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            resp = json.loads(r.read().decode())
        return json.loads(resp.get("response") or "{}")
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return None


def main() -> None:
    with IN.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    done: set[str] = set()
    if OUTF.exists():
        for line in OUTF.read_text(encoding="utf-8").splitlines():
            try:
                done.add(json.loads(line)["narration_id"])
            except (json.JSONDecodeError, KeyError):
                continue

    # Un-timed posts are previews, half-time summaries and sign-offs; they carry
    # no minute so they cannot be joined to a foul. Skip them.
    todo = [
        r for r in rows
        if r["narration_id"] not in done and r["minute_num"] != ""
    ]
    print(f"{len(rows):,} candidates, {len(done):,} already coded, "
          f"{len(todo):,} minute-stamped to go  [{MODEL}, {WORKERS} workers]")

    t0 = time.time()
    failed = 0
    lock = threading.Lock()
    counter = {"n": 0}

    def work(r: dict, out) -> None:
        code = classify(r["text"], r["minute_num"])
        with lock:
            counter["n"] += 1
            i = counter["n"]
            if code is None:
                nonlocal_failed[0] += 1
            if i % 25 == 0 or i == len(todo):
                rate = i / max(time.time() - t0, 1e-9)
                print(f"  [{i}/{len(todo)}] {rate:.2f}/s  "
                      f"~{(len(todo) - i) / rate / 60 if rate else 0:.0f} min left  "
                      f"failed={nonlocal_failed[0]}", flush=True)
        if code is None:
            return
        rec = {
            "narration_id": r["narration_id"],
            "event_id": r["event_id"],
            "fixture": r["fixture"],
            "stage": r["stage"],
            "outlet_id": r["outlet_id"],
            "minute_num": r["minute_num"],
            "opta_foul_id": r["opta_foul_id"],
            "opta_foul_team": r["opta_foul_team"],
            "opta_carded": r["opta_carded"],
            "text": r["text"],
            **{k: code.get(k) for k in (
                "is_incident", "kind", "offending_team", "offending_player",
                "severity", "writer_card_view")},
        }
        with lock:
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
            out.flush()

    nonlocal_failed = [0]
    with OUTF.open("a", encoding="utf-8") as out:
        with ThreadPoolExecutor(max_workers=WORKERS) as ex:
            list(ex.map(lambda r: work(r, out), todo))
    failed = nonlocal_failed[0]

    print(f"done in {(time.time() - t0) / 60:.1f} min, {failed} failed")


if __name__ == "__main__":
    main()
