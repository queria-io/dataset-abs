{# ASGS の層の列を、その層のコード・名前と上の層のコード・名前の順に並べる。
   原典の列名は <層>_CODE_2021・<層>_NAME_2021（州は STATE_）。メッシュブロックと SA1 には名前が無い。
   メッシュブロックのコードは mesh_block_code にする（gnaf の住所と同じ名前）。 #}
{% macro asgs_columns(level) -%}
{%- set chain = ['mb', 'sa1', 'sa2', 'sa3', 'sa4', 'gccsa', 'state'] -%}
{%- set unnamed = ['mb', 'sa1'] -%}
{%- for l in chain[chain.index(level):] %}
    "{{ l | upper }}_CODE_2021" as {{ 'mesh_block' if l == 'mb' else l }}_code,
    {%- if l not in unnamed %}
    "{{ l | upper }}_NAME_2021" as {{ l }}_name,
    {%- endif %}
{%- endfor %}
{%- endmacro %}
