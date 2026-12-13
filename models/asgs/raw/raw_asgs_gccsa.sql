{# ASGS 第 3 版の GCCSA の層。pipelines/abs.py が GeoPackage から書いた Parquet をそのまま読む（形は WKB）。 #}

select * from read_parquet('data/abs/asgs/gccsa.parquet')
