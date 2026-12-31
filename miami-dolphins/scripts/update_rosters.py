#!/usr/bin/env python3
"""Refresh the Dolphins roster snapshots from nflverse."""

import argparse
import csv
import io
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "src/data/rosters.json"
BASE = "https://github.com/nflverse/nflverse-data/releases/download"
FIRST_SEASON = 1966
FIRST_DEPTH_SEASON = 2001


def rows(url):
    with urlopen(url, timeout=120) as response:
        yield from csv.DictReader(io.TextIOWrapper(response, encoding="utf-8-sig"))


def player_identity(row, year):
    name = row.get("full_name", "").strip()
    if not name:
        raise ValueError(f"{year} roster contains a Miami player without a name")
    number = row.get("jersey_number", "").strip()
    if not number or (number == "0" and year < 2023):
        number = None
    player_id = row.get("gsis_id", "").strip() or f"{name}|{number or ''}"
    return player_id, name, number


def load_roster(year):
    players = {}
    url = f"{BASE}/rosters/roster_{year}.csv"
    for row in rows(url):
        if row.get("team") != "MIA":
            continue
        key, name, number = player_identity(row, year)
        player = {
            "id": key,
            "name": name,
            "position": row.get("position", "").strip() or None,
            "number": number,
            "status": row.get("status", "").strip() or None,
        }
        if key in players and players[key] != player:
            raise ValueError(f"{year} roster contains conflicting entries for {name}")
        players[key] = player
    if not players:
        raise ValueError(f"No Miami roster data found for {year}")
    return sorted(players.values(), key=lambda player: (player["name"].casefold(), player["id"]))


def load_season_limits():
    limits = {}
    for row in rows(f"{BASE}/schedules/games.csv"):
        if row.get("game_type") != "REG" or "MIA" not in (row.get("home_team"), row.get("away_team")):
            continue
        year, date, week = int(row["season"]), row["gameday"], int(row["week"])
        if year not in limits or date > limits[year]["date"]:
            limits[year] = {"date": date, "week": week}
    return limits


def load_depth(year, season_limit):
    snapshots = {}
    url = f"{BASE}/depth_charts/depth_charts_{year}.csv"
    for row in rows(url):
        if "club_code" in row:
            if row["club_code"] != "MIA" or row.get("game_type") != "REG":
                continue
            snapshot = int(row["week"])
            if snapshot > season_limit["week"]:
                continue
            rank = row.get("depth_team", "")
            formation = row.get("formation", "")
        elif "team" in row:
            if row["team"] != "MIA":
                continue
            snapshot = row.get("dt", "")
            if snapshot[:10] > season_limit["date"]:
                continue
            rank = row.get("pos_rank", "")
            formation = None
        else:
            raise ValueError(f"Unrecognized depth chart format for {year}")
        if not snapshot or not rank.isdigit():
            continue
        chart = snapshots.setdefault(snapshot, {"ranks": {}, "coverage": set()})
        chart["coverage"].add((formation, int(rank)))
        player_id = row.get("gsis_id", "").strip()
        if player_id:
            ranks = chart["ranks"]
            ranks[player_id] = min(ranks.get(player_id, int(rank)), int(rank))
    if not snapshots:
        raise ValueError(f"No Miami depth chart data found for {year}")
    required = {("Offense", 1), ("Offense", 2), ("Defense", 1), ("Defense", 2)}
    complete = [
        snapshot for snapshot, chart in snapshots.items()
        if required.issubset(chart["coverage"]) or {(None, 1), (None, 2)}.issubset(chart["coverage"])
    ]
    latest = max(complete or snapshots)
    ranks = snapshots[latest]["ranks"]
    if not ranks:
        raise ValueError(f"No player identifiers in Miami depth chart for {year}")
    label = f"Week {latest}" if isinstance(latest, int) else latest[:10]
    return {"snapshot": label, "ranks": ranks, "incomplete": not bool(complete)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--recent", action="store_true", help="Refresh this year and the previous year")
    options.add_argument("--from-year", type=int, help="Refresh seasons from this year onward")
    args = parser.parse_args()
    current_year = datetime.now(timezone.utc).year
    existing = json.loads(OUTPUT.read_text(encoding="utf-8")) if OUTPUT.exists() else None
    if args.recent or args.from_year is not None:
        if not existing:
            raise FileNotFoundError("Full roster snapshot is required before a partial refresh")
        data = json.loads(json.dumps(existing))
        first_year = max(FIRST_SEASON, current_year - 1) if args.recent else args.from_year
        if not FIRST_SEASON <= first_year <= current_year:
            parser.error(f"--from-year must be between {FIRST_SEASON} and {current_year}")
        years = range(first_year, current_year + 1)
    else:
        data = {"seasons": {}}
        years = range(FIRST_SEASON, current_year + 1)

    season_limits = load_season_limits()
    for year in years:
        print(f"Updating {year}...", flush=True)
        try:
            players = load_roster(year)
        except HTTPError as error:
            if error.code == 404 and year == current_year:
                print(f"No roster published yet for {year}; preserving existing data.", file=sys.stderr)
                continue
            raise
        depth = None
        if year >= FIRST_DEPTH_SEASON:
            if year not in season_limits and year == current_year:
                depth = data["seasons"].get(str(year), {}).get("depth")
                print(f"No regular-season schedule published yet for {year}; preserving depth data.", file=sys.stderr)
            else:
                try:
                    if year not in season_limits:
                        raise ValueError(f"No regular-season schedule found for {year}")
                    depth = load_depth(year, season_limits[year])
                except HTTPError as error:
                    if error.code != 404 or year != current_year:
                        raise
                    depth = data["seasons"].get(str(year), {}).get("depth")
                    print(f"No depth chart published yet for {year}; preserving existing data.", file=sys.stderr)
        data["seasons"][str(year)] = {"players": players, "depth": depth}

    if not data["seasons"]:
        raise ValueError("No seasons were loaded")
    if not existing or existing.get("seasons") != data["seasons"]:
        data["generatedAt"] = datetime.now(timezone.utc).isoformat()
    else:
        data["generatedAt"] = existing.get("generatedAt")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"Saved {len(data['seasons'])} seasons to {OUTPUT}")


if __name__ == "__main__":
    main()
