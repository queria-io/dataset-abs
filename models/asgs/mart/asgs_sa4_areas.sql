{# ASGS 第 3 版（2021 年 7 月〜2026 年 6 月）の SA4。1 行が 1 地域。コードの順に並べる。 #}

select * from {{ ref('stg_asgs_sa4') }}
order by sa4_code
