{# 2021 年国勢調査 GCP の G60（SA1 別）。pipelines/abs.py が CSV をつないで書いた Parquet をそのまま読む。
   tools/generate_census.py が作ったファイル。手で直さない。 #}

select * from read_parquet('data/abs/census/g60.parquet')
