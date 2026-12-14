#!/usr/bin/env bash
# Queria に公開する（Apply が呼ぶ）。shared の build-fdl.sh は、Queria にデータセットが
# もうある前提で動き、作る手順を持たない。そこで最初の Apply だけ、ここで abs を作る。
#
# 作るのに使うトークンは、Apply のジョブの OIDC から shared/scripts/queria_token.py が
# 1 時間だけもらうもの（手元では FDL_TOKEN か QUERIA_TOKEN）。リポジトリにシークレットは置かない。
# 既にあれば Queria は 409（dataset_exists）を返すので、そのまま進む。
# Queria が作るのはデータセットの登録だけで、置き場所に fdl.json と HEAD は無い。
# それが無いと build-fdl.sh の fdl branch / clone が止まるので、fdl init で置く（あれば何もしない）。
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
name=abs
owner=queria

if ! curl -sfo /dev/null "https://data.queria.io/datasets/$owner/$name/fdl.json"; then
    token="$(python3 "$here/../shared/scripts/queria_token.py")"
    answer="$(mktemp)"
    status="$(curl -sS -o "$answer" -w '%{http_code}' -X POST "${QUERIA_API_URL:-https://queria.io}/api/datasets" \
        -H "Authorization: Bearer $token" -H "Content-Type: application/json" \
        -H "User-Agent: queria-build/create-dataset" \
        -d "{\"owner\":\"$owner\",\"name\":\"$name\",\"visibility\":\"public\"}")"
    case "$status" in
    201) echo "created $owner/$name on Queria" ;;
    409) echo "$owner/$name already exists on Queria" ;;
    *)
        echo "could not create $owner/$name on Queria (HTTP $status): $(cat "$answer")" >&2
        exit 1
        ;;
    esac
    FDL_TOKEN="$token" uv run fdl init "https://data.queria.io/datasets/$owner/$name/"
fi

exec "$here/../shared/scripts/build-fdl.sh" "$@"
