---
title: Map a 2021 Census figure by SA1
order: 1
---

The 2021 Census tables in `abs.census_2021` have one row per SA1 (Statistical Area Level 1). Join them to `abs.asgs.sa1_areas` by `sa1_code` to put each figure on its boundary.

## Find the column you need

Census column names are short. `abs.census_2021.cells` says what each one counts.

```sql
SELECT table_id, short_name, long_name
FROM abs.census_2021.cells
WHERE long_name ILIKE '%median%'
ORDER BY table_id, short_name
```

## Median weekly rent on the map

`g02` holds the medians and averages. This gives each SA1 in Greater Melbourne its boundary and its median weekly rent, ready for a choropleth.

```sql
SELECT a.sa1_code, a.sa2_name, g.Median_rent_weekly, a.geometry
FROM abs.asgs.sa1_areas a
JOIN abs.census_2021.g02 g USING (sa1_code)
WHERE a.gccsa_name = 'Greater Melbourne'
```

## Roll SA1 counts up to SA2

Counts add up across areas; medians do not. `g01` holds counts of people, so sum them by the SA2 each SA1 belongs to.

```sql
SELECT a.sa2_code, a.sa2_name, sum(g.Tot_P_P) AS persons
FROM abs.asgs.sa1_areas a
JOIN abs.census_2021.g01 g USING (sa1_code)
WHERE a.state_name = 'Tasmania'
GROUP BY ALL
ORDER BY persons DESC
```

The ABS adjusts small counts at random to protect privacy, so sums over SA1 can differ a little from the SA2 tables the ABS publishes.
