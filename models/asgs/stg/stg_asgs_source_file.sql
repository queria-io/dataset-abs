{# ファイルを取得した記録のうち、このスキーマの表の元になったもの（file = 'asgs'）。 #}

select
    file,
    title,
    page_url,
    url as source_url,
    sha256,
    bytes,
    media_type,
    cast(retrieved_at as timestamptz) as retrieved_at,
    etag,
    last_modified
from {{ ref('raw_asgs_source_file') }}
where file = 'asgs'
