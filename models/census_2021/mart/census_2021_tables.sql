{# 2021 年国勢調査の GCP の表。1 行が 1 表（G01 など）。 #}

select * from {{ ref('stg_census_tables') }}
order by table_id
