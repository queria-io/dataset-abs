{# DataPack の列（セル）の説明。pipelines/abs.py が Metadata の xlsx から書いた ndjson をそのまま読む。 #}

select *
from read_json(
    'data/abs/census/cells.ndjson',
    format = 'newline_delimited',
    columns = {
        table_id: 'VARCHAR',
        short_name: 'VARCHAR',
        long_name: 'VARCHAR',
        profile_table: 'VARCHAR',
        column_heading: 'VARCHAR'
    }
)
