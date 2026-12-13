{# STATE の層の列名を付け替え、形を geometry にする。 #}

select{{ asgs_columns('state') }}
    "CHANGE_FLAG_2021" as change_flag,
    "CHANGE_LABEL_2021" as change_label,
    "AREA_ALBERS_SQKM" as area_km2,
    "ASGS_LOCI_URI_2021" as uri,
    st_geomfromwkb(geometry) as geometry
from {{ ref('raw_asgs_state') }}
