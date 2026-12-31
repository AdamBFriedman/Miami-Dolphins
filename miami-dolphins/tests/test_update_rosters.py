import unittest
import json
from pathlib import Path
from unittest.mock import patch

from scripts.update_rosters import load_depth, load_roster, load_season_limits


class RosterUpdaterTests(unittest.TestCase):
    def test_snapshot_covers_every_season_from_1966(self):
        path = Path(__file__).resolve().parents[1] / "src/data/rosters.json"
        seasons = json.loads(path.read_text(encoding="utf-8"))["seasons"]
        newest = max(map(int, seasons))
        self.assertEqual(set(map(int, seasons)), set(range(1966, newest + 1)))
        self.assertTrue(all(season["players"] for season in seasons.values()))

    def test_schedule_limits_use_the_last_miami_regular_season_game(self):
        games = [
            {"season": "2007", "game_type": "REG", "home_team": "MIA", "away_team": "NE", "gameday": "2007-09-10", "week": "1"},
            {"season": "2007", "game_type": "REG", "home_team": "NE", "away_team": "MIA", "gameday": "2007-12-30", "week": "17"},
            {"season": "2007", "game_type": "POST", "home_team": "MIA", "away_team": "NE", "gameday": "2008-01-05", "week": "18"},
        ]
        with patch("scripts.update_rosters.rows", return_value=iter(games)):
            self.assertEqual(load_season_limits()[2007], {"date": "2007-12-30", "week": 17})

    def test_weekly_depth_ignores_postseason_and_later_weeks(self):
        charts = [
            {"club_code": "MIA", "game_type": "REG", "week": "16", "formation": "Offense", "depth_team": "1", "gsis_id": "p1"},
            {"club_code": "MIA", "game_type": "REG", "week": "16", "formation": "Offense", "depth_team": "2", "gsis_id": "p1"},
            {"club_code": "MIA", "game_type": "REG", "week": "16", "formation": "Defense", "depth_team": "1", "gsis_id": "p2"},
            {"club_code": "MIA", "game_type": "REG", "week": "16", "formation": "Defense", "depth_team": "2", "gsis_id": "p3"},
            {"club_code": "MIA", "game_type": "REG", "week": "17", "formation": "Offense", "depth_team": "1", "gsis_id": "p4"},
            {"club_code": "MIA", "game_type": "REG", "week": "18", "formation": "Offense", "depth_team": "1", "gsis_id": "p5"},
            {"club_code": "MIA", "game_type": "POST", "week": "18", "formation": "Defense", "depth_team": "1", "gsis_id": "p6"},
        ]
        with patch("scripts.update_rosters.rows", return_value=iter(charts)):
            self.assertEqual(load_depth(2007, {"week": 17, "date": "2007-12-30"}), {
                "snapshot": "Week 16", "ranks": {"p1": 1, "p2": 1, "p3": 2}, "incomplete": False
            })

    def test_dated_depth_excludes_offseason_and_uses_latest_rank(self):
        charts = [
            {"team": "MIA", "dt": "2025-12-31T12:00:00Z", "pos_rank": "1", "gsis_id": "old"},
            {"team": "MIA", "dt": "2026-01-04T12:00:00Z", "pos_rank": "2", "gsis_id": "current"},
            {"team": "MIA", "dt": "2026-01-04T12:00:00Z", "pos_rank": "1", "gsis_id": "starter"},
            {"team": "MIA", "dt": "2026-02-01T12:00:00Z", "pos_rank": "1", "gsis_id": "offseason"},
        ]
        with patch("scripts.update_rosters.rows", return_value=iter(charts)):
            self.assertEqual(load_depth(2025, {"week": 18, "date": "2026-01-04"}), {
                "snapshot": "2026-01-04", "ranks": {"current": 2, "starter": 1}, "incomplete": False
            })

    def test_old_placeholder_zero_is_not_displayed_as_a_jersey_number(self):
        player = {"team": "MIA", "full_name": "A Player", "gsis_id": "p1", "jersey_number": "0"}
        with patch("scripts.update_rosters.rows", return_value=iter([player])):
            self.assertIsNone(load_roster(1995)[0]["number"])
        with patch("scripts.update_rosters.rows", return_value=iter([player])):
            self.assertEqual(load_roster(2026)[0]["number"], "0")


if __name__ == "__main__":
    unittest.main()
