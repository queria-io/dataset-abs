# ABS statistical areas and 2021 Census

Statistical areas of Australia and the 2021 Census from the [Australian Bureau of Statistics](https://www.abs.gov.au/) (ABS), as tables you can query with SQL and join to each other by area code.

## Tables

- `abs.asgs.*`: boundaries of the Australian Statistical Geography Standard (ASGS) Edition 3, the edition the 2021 Census uses. `mesh_blocks`, `sa1_areas`, `sa2_areas`, `sa3_areas`, `sa4_areas`, `greater_capital_city_areas` and `states`, each with the codes and names of the areas above it, its area and its boundary (GDA2020)
- `abs.census_2021.g01` to `g62` (as the DataPack has them): the 2021 Census General Community Profile, one table per profile table, one row per SA1. Column names are the DataPack's short headers
- `abs.census_2021.tables` and `abs.census_2021.cells`: what each census table and column counts
- `abs.*.source_files`: the files the tables were built from

The SA1 code (`sa1_code`) joins census tables to SA1 boundaries, and to addresses in the `gnaf` dataset.

## Attribution

Source: Australian Bureau of Statistics, [ASGS Edition 3 digital boundary files](https://www.abs.gov.au/statistics/standards/australian-statistical-geography-standard-asgs/edition-3-july-2021-june-2026/access-and-downloads/digital-boundary-files) and [2021 Census of Population and Housing General Community Profile DataPack](https://www.abs.gov.au/census/find-census-data/datapacks), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

The data was processed by Queria: boundary layers were converted to tables, the census CSV files of each table were joined into one table, and the SA1 code column was renamed to `sa1_code`.

## Notes

- The ABS adjusts small census counts at random to protect privacy, so cells do not always add up to the totals
- ASGS Edition 4 (from July 2026) uses different codes. Join areas within one edition

## License

The code in this repository is licensed under [MIT](LICENSE.md). The license does not cover the data. See the source notes for the terms that apply to the data.
