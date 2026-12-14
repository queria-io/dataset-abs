{# 2021 年国勢調査 GCP の G17。1 行が 1 SA1。
   tools/generate_census.py が作ったファイル。手で直さない。 #}

select * from {{ ref('stg_census_g17') }}
order by sa1_code
