{# 表の一覧。表の ID は G01 のように 2 桁にそろえてある。 #}

select distinct
    table_id,
    table_name,
    population
from {{ ref('raw_census_tables') }}
