{# DataPack の表の一覧。pipelines/abs.py が Metadata の xlsx から書いた ndjson をそのまま読む。 #}

select *
from read_json(
    'data/abs/census/tables.ndjson',
    format = 'newline_delimited',
    columns = {table_id: 'VARCHAR', table_name: 'VARCHAR', population: 'VARCHAR'}
)
