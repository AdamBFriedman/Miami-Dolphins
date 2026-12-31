import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.update_photos import find_wikidata_images, main, photo_metadata


class PhotoUpdaterTests(unittest.TestCase):
    def setUp(self):
        self.info = {
            "thumburl": "https://upload.wikimedia.org/photo.jpg",
            "descriptionurl": "https://commons.wikimedia.org/wiki/File:Photo.jpg",
            "extmetadata": {
                "Artist": {"value": '<a href="https://example.com">Photo Author</a>'},
                "LicenseShortName": {"value": "CC BY-SA 2.0"},
                "LicenseUrl": {"value": "http://creativecommons.org/licenses/by-sa/2.0"},
                "AttributionRequired": {"value": "true"},
            },
        }

    def test_preserves_creator_source_and_license_for_attribution(self):
        photo = photo_metadata(self.info)
        self.assertEqual(photo["author"], "Photo Author")
        self.assertEqual(photo["license"], "CC BY-SA 2.0")
        self.assertEqual(photo["licenseUrl"], "https://creativecommons.org/licenses/by-sa/2.0")
        self.assertEqual(photo["source"], self.info["descriptionurl"])
        self.assertTrue(photo["resized"])

    def test_skips_unlicensed_or_unattributed_images(self):
        self.info["extmetadata"]["Artist"]["value"] = ""
        self.assertIsNone(photo_metadata(self.info))
        self.info["extmetadata"]["Artist"]["value"] = "Author"
        self.info["extmetadata"]["LicenseShortName"]["value"] = "All rights reserved"
        self.assertIsNone(photo_metadata(self.info))
        self.info["extmetadata"]["LicenseShortName"]["value"] = "CC BY-SA 2.0"
        self.info["thumburl"] = "https://example.com/not-commons.jpg"
        self.assertIsNone(photo_metadata(self.info))

    def test_ambiguous_player_identity_is_not_matched(self):
        def claim(value):
            return {"mainsnak": {"datavalue": {"value": value}}}
        entity = {"claims": {
            "P569": [claim({"time": "+1990-01-01T00:00:00Z"})],
            "P106": [claim({"id": "Q19204627"})],
            "P18": [claim("Photo.jpg")],
        }}
        wikipedia = {"query": {"pages": [
            {"title": "Player Name", "pageprops": {"wikibase_item": "Q1"}},
            {"title": "Player Name (American football)", "pageprops": {"wikibase_item": "Q2"}},
        ]}}
        wikidata = {"entities": {"Q1": entity, "Q2": entity}}
        with patch("scripts.update_photos.request_json", side_effect=[wikipedia, wikidata]):
            self.assertEqual(find_wikidata_images({"player": ("Player Name", "1990-01-01")}), {})

    def test_recent_refresh_does_not_restore_historically_ambiguous_identity(self):
        safe = ("Safe Player", "1990-01-01")
        ambiguous = ("Ambiguous Player", "1991-01-01")
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "photos.json"
            output.write_text(json.dumps({"generatedAt": "2026-01-01T00:00:00Z", "photos": {"ambiguous": {}}}))
            with (
                patch("scripts.update_photos.OUTPUT", output),
                patch("sys.argv", ["update_photos.py", "--recent"]),
                patch("scripts.update_photos.find_identities", side_effect=[
                    {"safe": safe}, {"safe": safe, "ambiguous": ambiguous},
                ]),
                patch("scripts.update_photos.find_wikidata_images", return_value={}) as lookup,
                patch("scripts.update_photos.find_commons_metadata", return_value={}),
            ):
                main()
            lookup.assert_called_once_with({"safe": safe})
            self.assertNotIn("ambiguous", json.loads(output.read_text())["photos"])


if __name__ == "__main__":
    unittest.main()
