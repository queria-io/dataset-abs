{# 2021 年国勢調査 GCP の G39。1 行が 1 SA1。
   tools/generate_census.py が作ったファイル。手で直さない。 #}

select * from {{ ref('stg_census_g39') }}
order by sa1_code
