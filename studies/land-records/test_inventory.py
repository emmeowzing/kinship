import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from adapters.chelsea import lookup
from build_inventory import plan_sources


class DirectoryTests(TestCase):
    def test_county_can_have_assessor_and_recording_sources(self):
        seed = Path(__file__).with_name("sources.json")
        rows = [
            ("25025", "MA", "Suffolk County", "state"),
            ("25017", "MA", "Middlesex County", "state"),
        ]
        items = {s["id"]: ids for s, ids in plan_sources(rows, seed)}
        self.assertEqual(items["ma-suffolk-recorded-land"], ["25025"])
        self.assertCountEqual(items["ma-massgis-assessors"], ["25017", "25025"])

    def test_cross_state_incorrect_link_rejected(self):
        with TemporaryDirectory() as directory:
            path = Path(directory, "test.json")
            path.write_text(
                json.dumps([{"state": "MA", "id": "wrong", "county_geoids": ["01001"]}])
            )
            with self.assertRaisesRegex(ValueError, "invalid county"):
                plan_sources([("01001", "AL", "Autauga County", "state")], path)


class AssessorTests(TestCase):
    def test_candidate_deed_does_not_assert_ownership(self):
        with patch("adapters.chelsea.urlopen") as open_url:
            open_url.return_value.__enter__.return_value.read.return_value = json.dumps(
                {
                    "features": [
                        {
                            "attributes": {
                                "SITE_ADDR": "12 SAMPLE ST",
                                "LS_BOOK": "22",
                                "LS_PAGE": "008",
                            }
                        },
                        {
                            "attributes": {
                                "SITE_ADDR": "12 SAMPLE ST UNIT 1",
                                "REM_PRCL_LOCN_APT": "1",
                            }
                        },
                    ]
                }
            ).encode()
            result = lookup("12 SAMPLE ST")
            self.assertFalse(result["ownership_verified"])
            self.assertTrue(result["unit_disambiguation_needed"])
            self.assertTrue(
                result["candidates"][0]["candidate_deed_url"].endswith("Book=22&Page=8")
            )
            self.assertNotIn("owner", str(result["candidates"][0]).lower())

    def test_malformed_selectors_do_not_make_requests(self):
        for address, unit in [("1 MAIN_%", None), ("12 SAMPLE ST", "2/3")]:
            with (
                self.subTest(address=address, unit=unit),
                self.assertRaises(ValueError),
            ):
                lookup(address, unit)


class MatchingTests(TestCase):
    def test_name_alone_never_asserts_ownership(self):
        from match import classify

        person = {
            "aliases": ["Jane Example"],
            "scope": "deceased",
            "county_geoids": ["25025"],
        }
        record = {
            "party_name": "JANE EXAMPLE",
            "county_geoid": "25025",
            "source_kind": "recorded_instrument",
        }
        self.assertEqual(classify(person, record), "name_and_county_lead")
        self.assertEqual(
            classify(person | {"scope": "unknown"}, record), "out_of_scope"
        )
        person["death_year"] = 1970
        self.assertEqual(classify(person, record | {"year": 1980}), "date_conflict")
