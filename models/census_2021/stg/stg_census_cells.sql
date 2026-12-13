{# 列（セル）の説明。DataPack の CSV の列名（short_name）と、意味の分かる長い名前（long_name）。 #}

select distinct
    table_id,
    short_name,
    long_name,
    profile_table,
    column_heading
from {{ ref('raw_census_cells') }}
