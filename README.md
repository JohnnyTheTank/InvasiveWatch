# InvasiveWatch

[![On GitHub's Eye View](https://img.shields.io/badge/on-GitHub's_Eye_View-39d0ff)](https://johnnythetank.github.io/githubs-eye-view/#layers=ann-arbor-invasive-plants)

InvasiveWatch is a static website for exploring invasive-species observations in Ann Arbor, Michigan. It displays research-grade observations from iNaturalist on an interactive map, with species and date filters, observation details, summary statistics, and a heat map.

The website files are in `docs/`. Its observation data is stored in `docs/data/observations.csv`. The `main.py` script collects observations from the iNaturalist API using the species and locations in `config/config.json`.

## Features

- Interactive map with species-colored observation markers.
- Filters for species and observation date.
- Observation details and links to iNaturalist.
- Counts for observations and tracked species, plus the latest observation date.
- Optional heat map showing observation density.
- FAQ page at `docs/faq.html`.

## Data and collection

The collection configuration currently selects 11 species and the Ann Arbor iNaturalist place with ID `50095`. The API request asks for research-grade observations from the configured start date and place. Observations without coordinates are skipped. Geographic selection relies on the iNaturalist place filter; the collector does not apply a separate latitude/longitude boundary check.

The CSV contains these columns: `id`, `place_id`, `country`, `state`, `city`, `species`, `common_name`, `longitude`, `latitude`, and `observed_on`. It does not store the iNaturalist quality grade because the API request filters on that field before saving results.

The collector uses `data/last_run.json` to select a date range that starts eight days before the previous successful run. It updates that file after all configured species and locations have been retrieved. When saving, it skips IDs already present in the CSV. Run collection from the repository root:

```sh
python3 main.py
```

Collection makes requests to the iNaturalist API and appends new observations to `docs/data/observations.csv`. The code requires Python 3.12 or newer and the `requests` package. If needed, install the dependency with:

```sh
python3 -m pip install requests
```

## Run the website locally

From the repository root, start Python's local web server:

```sh
python3 -m http.server 8000
```

Then open:

- Dashboard: <http://localhost:8000/docs/>
- FAQ: <http://localhost:8000/docs/faq.html>

The website loads its observation data from the CSV in `docs/data/`.

## Run the tests

The tests use Python's built-in `unittest` framework. They mock the iNaturalist API, so they make no observation API calls. Any CSV files created by the tests are temporary files inside `tests/` and are removed when each test finishes. The tests do not modify `docs/data/observations.csv`.

Run the complete test suite from the repository root:

```sh
python3 -m unittest discover -s tests -v
```

Run one test file at a time:

```sh
python3 -m unittest discover -s tests -p 'test_api_retrieval.py' -v
python3 -m unittest discover -s tests -p 'test_main_collection.py' -v
```

The `-v` option prints each test name and its pass/fail status. The tests also print progress messages describing the code paths and checks they reach.

### Test purposes

`tests/test_api_retrieval.py` covers `get_api_call.py`:

- `test_requests_research_observations_for_selected_species_and_place` checks the requested species, date, place ID, and research-grade filter.
- `test_skips_observations_without_coordinates` checks that results without coordinates are discarded.
- `test_maps_api_fields_into_csv_schema` checks how API observation fields are mapped into a CSV row.
- `test_csv_output_has_expected_columns_and_deduplicates_repeated_runs` checks the CSV columns and that a repeated collection run does not append an existing observation ID again.

`tests/test_main_collection.py` covers `main.py`:

- `test_collects_each_configured_species_and_saves_csv_and_last_run` checks that every configured species is requested and that successful collection writes observations and updates the last-run date.
- `test_failed_species_request_does_not_advance_last_run` checks that a failed request stops collection before writing the CSV or advancing the last-run date.

## Technologies

- HTML, CSS, and JavaScript for the website.
- Leaflet for the interactive map and heat-map layer.
- PapaParse for loading the CSV in the browser.
- OpenStreetMap for map tiles.
- Python and the iNaturalist API for data collection.

## Contributing and contact

Suggestions and contributions are welcome. Please open an issue or contact Eleanor Stiles at [stilesel@umich.edu](mailto:stilesel@umich.edu).
