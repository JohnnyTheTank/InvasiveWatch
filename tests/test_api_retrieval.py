import sys
import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import get_api_call


class FakeResponse:
    def __init__(self, results):
        self.results = results

    def raise_for_status(self):
        pass

    def json(self):
        return {"results": self.results}


class FakeSession:
    def __init__(self, responses):
        self.headers = {}
        self.responses = list(responses)
        self.calls = []

    def get(self, url, params, timeout):
        self.calls.append((url, params.copy(), timeout))
        return self.responses.pop(0)


def observation(obs_id, coordinates=(-83.74, 42.28), taxon_name="Lonicera maackii"):
    return {
        "id": obs_id,
        "observed_on": "2026-11-11",
        "geojson": {"coordinates": list(coordinates)} if coordinates else {},
        "taxon": {
            "id": 123,
            "name": taxon_name,
            "preferred_common_name": "Amur honeysuckle",
        },
    }


class ApiRetrievalTests(unittest.TestCase):
    def setUp(self):
        self.location = {
            "place_id": 50095,
            "country": "United States",
            "state": "Michigan",
            "city": "Ann Arbor",
        }

    def test_requests_research_observations_for_selected_species_and_place(self):
        print("  get_api_call.get_posts: checking species, place, date, and research-grade request parameters", file=sys.stderr, flush=True)
        session = FakeSession([FakeResponse([observation(42)])])
        with patch.object(get_api_call.requests, "Session", return_value=session):
            rows = get_api_call.get_posts(
                "Lonicera maackii", "2026-01-01", self.location
            )

        self.assertEqual(len(rows), 1)
        self.assertEqual(len(session.calls), 1)
        params = session.calls[0][1]
        self.assertEqual(params["taxon_name"], "Lonicera maackii")
        self.assertEqual(params["place_id"], 50095)
        self.assertEqual(params["quality_grade"], "research")
        self.assertEqual(params["d1"], "2026-01-01")
        print("  PASS: request parameters and returned observation checked", file=sys.stderr, flush=True)

    def test_skips_observations_without_coordinates(self):
        print("  get_api_call.get_posts: checking coordinate validation", file=sys.stderr, flush=True)
        session = FakeSession([
            FakeResponse([observation(42, coordinates=None)]),
        ])
        with patch.object(get_api_call.requests, "Session", return_value=session):
            rows = get_api_call.get_posts(
                "Lonicera maackii", "2026-01-01", self.location
            )

        self.assertEqual(rows, [])
        print("  PASS: observation without coordinates was skipped", file=sys.stderr, flush=True)

    def test_maps_api_fields_into_csv_schema(self):
        print("  get_api_call.get_posts: checking API-to-CSV field mapping", file=sys.stderr, flush=True)
        session = FakeSession([FakeResponse([observation(42)])])
        with patch.object(get_api_call.requests, "Session", return_value=session):
            rows = get_api_call.get_posts(
                "Lonicera maackii", "2026-01-01", self.location
            )

        self.assertEqual(
            rows,
            [{
                "id": 42,
                "place_id": 50095,
                "country": "United States",
                "state": "Michigan",
                "city": "Ann Arbor",
                "species": "Lonicera maackii",
                "common_name": "Amur honeysuckle",
                "longitude": -83.74,
                "latitude": 42.28,
                "observed_on": "2026-11-11",
            }],
        )
        print("  PASS: all mapped fields and values match the expected row", file=sys.stderr, flush=True)

    def test_csv_output_has_expected_columns_and_deduplicates_repeated_runs(self):
        print("  get_api_call.posts_to_csv: checking CSV headers and repeated-run deduplication", file=sys.stderr, flush=True)
        row = {
            "id": "42",
            "place_id": 50095,
            "country": "United States",
            "state": "Michigan",
            "city": "Ann Arbor",
            "species": "Lonicera maackii",
            "common_name": "Amur honeysuckle",
            "longitude": -83.74,
            "latitude": 42.28,
            "observed_on": "2026-11-11",
        }
        tests_dir = Path(__file__).parent
        with tempfile.TemporaryDirectory(dir=tests_dir) as temp_dir:
            output = Path(temp_dir) / "collected_observations.csv"
            with patch.object(get_api_call, "DATA_FILE", output):
                get_api_call.posts_to_csv([row])
                get_api_call.posts_to_csv([row])

            with output.open(newline="") as csv_file:
                reader = csv.DictReader(csv_file)
                saved_rows = list(reader)

        self.assertEqual(reader.fieldnames, get_api_call.FIELDNAMES)
        self.assertEqual(len(saved_rows), 1)
        self.assertEqual(saved_rows[0]["id"], "42")
        print("  PASS: expected columns written and repeated ID stored once", file=sys.stderr, flush=True)


if __name__ == "__main__":
    unittest.main()
