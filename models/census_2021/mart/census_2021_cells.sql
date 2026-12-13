{# 2021 年国勢調査の GCP の列（セル）。1 行が 1 列。どの表のどの列が何を数えたものかを引く。 #}

select * from {{ ref('stg_census_cells') }}
order by table_id, short_name
