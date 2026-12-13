{# ファイルを取得した記録のうち、このスキーマの表の元になったもの（file = 'census_gcp'）。 #}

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
from {{ ref('raw_census_source_file') }}
where file = 'census_gcp'
