{# ASGS 第 3 版（2021 年 7 月〜2026 年 6 月）の SA3。1 行が 1 地域。コードの順に並べる。 #}

select * from {{ ref('stg_asgs_sa3') }}
order by sa3_code
