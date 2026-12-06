import sys
import csv
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import main


class MainCollectionTests(unittest.TestCase):
    def test_collects_each_configured_species_and_saves_csv_and_last_run(self):
        print("  main.main: checking configured species requests, CSV writing, and run-date update", file=sys.stderr, flush=True)
        config = main.load_json(main.CONFIG_FILE)
        species_names = [species["name"] for species in config["species"]]
        tests_dir = Path(__file__).parent
        with tempfile.TemporaryDirectory(dir=tests_dir) as temp_dir:
            temp = Path(temp_dir)
            config_path = temp / "config.json"
            config_path.write_text(json.dumps(config))
            csv_path = temp / "observations.csv"
            last_run_path = temp / "last_run.json"
            returned = {
                "id": "1", "place_id": 50095, "country": "United States",
                "state": "Michigan", "city": "Ann Arbor",
                "species": "Lonicera maackii", "common_name": "",
                "longitude": -83.74, "latitude": 42.28,
                "observed_on": "2026-11-11",
            }
            def fetch_species(species_name, earliest_date, location):
                row = returned.copy()
                row["id"] = str(species_names.index(species_name) + 1)
                row["species"] = species_name
                return [row]

            with (
                patch.object(main, "CONFIG_FILE", config_path),
                patch.object(main, "LAST_RUN_FILE", last_run_path),
                patch.object(main.get_api_call, "DATA_FILE", csv_path),
                patch.object(main.get_api_call, "get_posts", side_effect=fetch_species) as fetch,
            ):
                main.main()

            self.assertEqual(fetch.call_count, len(species_names))
            print(f"  reached get_api_call.get_posts for all {len(species_names)} configured species", file=sys.stderr, flush=True)
            self.assertEqual(
                [call.args[0] for call in fetch.call_args_list],
                species_names,
            )
            self.assertTrue(csv_path.exists())
            self.assertTrue(last_run_path.exists())
            self.assertIn("last_run", json.loads(last_run_path.read_text()))
            with csv_path.open(newline="") as csv_file:
                rows = list(csv.DictReader(csv_file))
            self.assertEqual(
                [row["id"] for row in rows],
                [str(index) for index in range(1, len(species_names) + 1)],
            )
            print("  PASS: requested species order, saved rows, and last-run marker verified", file=sys.stderr, flush=True)

    def test_failed_species_request_does_not_advance_last_run(self):
        print("  main.main: checking API failure handling and last-run protection", file=sys.stderr, flush=True)
        config = {
            "starting_date": "2022-10-29",
            "locations": [{
                "place_id": 50095,
                "country": "United States",
                "state": "Michigan",
                "city": "Ann Arbor",
            }],
            "species": [{"name": "Lonicera maackii"}],
        }
        tests_dir = Path(__file__).parent
        with tempfile.TemporaryDirectory(dir=tests_dir) as temp_dir:
            temp = Path(temp_dir)
            config_path = temp / "config.json"
            config_path.write_text(json.dumps(config))
            last_run_path = temp / "last_run.json"
            with (
                patch.object(main, "CONFIG_FILE", config_path),
                patch.object(main, "LAST_RUN_FILE", last_run_path),
                patch.object(main.get_api_call, "get_posts", return_value=None),
                patch.object(main.get_api_call, "posts_to_csv") as save_csv,
            ):
                with self.assertRaises(RuntimeError):
                    main.main()

            save_csv.assert_not_called()
            self.assertFalse(last_run_path.exists())
            print("  PASS: failed request stopped CSV writing and last-run update", file=sys.stderr, flush=True)


if __name__ == "__main__":
    unittest.main()
