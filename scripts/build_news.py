#!/usr/bin/env python3
"""Genereert static/data/news.json en static/version.json voor GitHub Pages."""

from datetime import datetime, timezone
import json
import os
import subprocess
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

from server import refresh_cache  # noqa: E402

APP_NAME = "PeterVroon Nieuws"
APP_VERSION = "1.4.0"

FEATURES = [
    "🔊 Natuurlijke Vrouwenstem & Alleen Nederlands (v1.4.0): Voorlezen kiest automatisch de meest natuurlijke Nederlandse vrouwenstem (zoals Fenna, Colette, Claire, Lotte of Google Nederlands), opgedeeld in vloeiende zinnen, en alle Engelstalige berichten zijn verwijderd.",
    "✝️ Rubriek Gospel (v1.3.0): Nieuwe rubriek met alleen blijde berichten, events, aanbiddingsmuziek en podcasts over het werk van Jezus (Opwekking, Sela, Doorbrekers, Revive.nl, Groot Nieuws Radio, Mozaiek) — gefilterd zonder zware dogmatiek.",
    "📖 In-App Bericht-lezer (v1.2.0): Berichten openen voortaan direct binnen de strakke donker-glazen omlijsting van PeterVroon Nieuws zelf (inclusief volledige tekst, afbeelding en voorleesfunctie), zonder dat je naar de originele website wordt weggestuurd.",
    "🎥 Peter Vroon & Bluescafé Apeldoorn (v1.1.0): Alle YouTube-video's van @petervroon én @bluescafeapeldoorn direct opgenomen in het nieuwsoverzicht en gebundeld onder de eigen '🎥 Peter Vroon'-knop met directe videospeler en volledige zoekfunctie.",
    "🏷️ Direct Zichtbare Versie & Update-check (v1.0.0): Prominente versie- en build-badge met groene statuspuls in de bovenbalk, gekoppeld aan version.json met automatische updatecontrole.",
    "💡 Dynamische Help & Handleiding (v1.0.0): Direct toegankelijke Help-modal met ✓ Altijd Actueel badge, volledig gesynchroniseerd met version.json.",
    "🌙 Smooth Donker Glas Design (v1.0.0): Afgeronde pillen en donkere glassmorphism-esthetiek zonder lompe witte blokken, geoptimaliseerd voor desktop, tablet en smartphone.",
    "🔍 Dynamisch Zoekscherm (v1.0.0): Razendsnel live zoeken met markering van zoektermen, snelle onderwerp-chips (Onafhankelijk, Kritisch, Gospel, Peter Vroon, Politiek, Tech & AI, Europa) en bronfilter.",
    "📰 Lezen, 🎬 Kijken & 🎧 Horen (v1.0.0): 100% onafhankelijk & kritisch Nederlands en Engels nieuws zonder DPG/mainstream — inclusief videospeler, persistente podcastspeler en voorleesfunctie.",
    "☁️ 100% GitHub Pages & Actions (v1.0.0): Elke 30 minuten automatisch ververst en uitgerold via GitHub Actions zonder lokale server.",
]


def get_git_hash() -> str:
    sha = os.environ.get("GITHUB_SHA", "").strip()
    if sha:
        return sha[:7]
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=ROOT_DIR,
            text=True,
        ).strip()
    except Exception:
        return "local"


def get_build_number() -> int:
    run_num = os.environ.get("GITHUB_RUN_NUMBER", "").strip()
    if run_num.isdigit():
        return int(run_num)
    try:
        count = subprocess.check_output(
            ["git", "rev-list", "--count", "HEAD"],
            cwd=ROOT_DIR,
            text=True,
        ).strip()
        return int(count)
    except Exception:
        return 1


def write_version_json(now_iso: str) -> str:
    version_path = os.path.join(ROOT_DIR, "static", "version.json")
    payload = {
        "app_name": APP_NAME,
        "version": APP_VERSION,
        "build": get_build_number(),
        "timestamp": now_iso,
        "git_hash": get_git_hash(),
        "features": FEATURES,
    }
    with open(version_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return version_path


def main() -> None:
    items, statuses, _ = refresh_cache(force=True)
    now_iso = datetime.now(timezone.utc).isoformat()
    sources = sorted({item["source"] for item in items})
    out_dir = os.path.join(ROOT_DIR, "static", "data")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "news.json")
    payload = {
        "lastUpdated": now_iso,
        "sources": sources,
        "sourcesStatus": statuses,
        "items": items,
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False)
    version_path = write_version_json(now_iso)
    print(f"Geschreven: {out_path} ({len(items)} items)")
    print(f"Geschreven: {version_path} (v{APP_VERSION} Build {get_build_number()})")


if __name__ == "__main__":
    main()
