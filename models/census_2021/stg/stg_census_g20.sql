{# SA1 のコードの列を sa1_code にする。ほかの列は DataPack の名前のまま。
   tools/generate_census.py が作ったファイル。手で直さない。 #}

select * rename (SA1_CODE_2021 as sa1_code)
from {{ ref('raw_census_g20') }}
