{# 取り込んだファイル。1 行が 1 ファイル。 #}

select * from {{ ref('stg_census_source_file') }}
