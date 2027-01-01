"""国勢調査の表ごとのモデルと説明を作る。

pipelines/abs.py が書いた data/abs/census/<表>.parquet・tables.ndjson・cells.ndjson を読み、
表ごとに models/census_2021/ の raw・stg・mart の SQL と <表>.fdl.yml を書き直す。
表や列が変わったとき（DataPack が改版されたとき）に実行して、出来たファイルをコミットする。

    uv run python -c "import main; main.fetch()"
    uv run python tools/generate_census.py
"""

import json
import sys
from pathlib import Path

import duckdb

CENSUS = Path("data/abs/census")
MODELS = Path("models/census_2021")
KEY = "SA1_CODE_2021"


def read_ndjson(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def columns(parquet: Path) -> list[str]:
    return [row[0] for row in duckdb.sql(f"DESCRIBE SELECT * FROM '{parquet}'").fetchall()]


def quote(text: str) -> str:
    """YAML の 1 行の文字列。"""
    return json.dumps(" ".join(text.split()), ensure_ascii=False)


def raw_sql(table: str) -> str:
    return (
        f"{{# 2021 年国勢調査 GCP の {table.upper()}（SA1 別）。pipelines/abs.py が CSV をつないで書いた Parquet をそのまま読む。\n"
        f"   tools/generate_census.py が作ったファイル。手で直さない。 #}}\n\n"
        f"select * from read_parquet('data/abs/census/{table}.parquet')\n"
    )


def stg_sql(table: str) -> str:
    return (
        f"{{# SA1 のコードの列を sa1_code にする。ほかの列は DataPack の名前のまま。\n"
        f"   tools/generate_census.py が作ったファイル。手で直さない。 #}}\n\n"
        f"select * rename ({KEY} as sa1_code)\nfrom {{{{ ref('raw_census_{table}') }}}}\n"
    )


def mart_sql(table: str) -> str:
    return (
        f"{{# 2021 年国勢調査 GCP の {table.upper()}。1 行が 1 SA1。\n"
        f"   tools/generate_census.py が作ったファイル。手で直さない。 #}}\n\n"
        f"select * from {{{{ ref('stg_census_{table}') }}}}\norder by sa1_code\n"
    )


def tabledoc(table: str, info: dict, names: list[str], cells: dict[str, dict]) -> str:
    table_id = table.upper()
    title = info.get("table_name") or table_id
    population = info.get("population")
    lines = [
        "$schema: https://fdl.queria.io/schemas/table/v1.json",
        f"table: census_2021.{table}",
        f"title: {quote(f'{table_id} {title}')}",
        "description: |-",
        f"  {table_id} of the 2021 Census General Community Profile, by Statistical Area Level 1 (SA1). One row is one SA1.",
    ]
    if population:
        lines.append(f"  The table counts {' '.join(population.split())}.")
    lines += [
        "",
        "  - Column names are the DataPack's short headers. census_2021.cells gives the long name of each",
        "  - Join sa1_code to asgs.sa1_areas for the boundary, or to gnaf.address.addresses for the addresses",
        "  - Small counts are randomly adjusted by the ABS to protect privacy, so cells do not always add up to the totals",
        "primary_key: [sa1_code]",
        "sources: [census]",
        "columns:",
        "  - name: sa1_code",
        "    title: SA1 code (2021)",
        "    entity: au.sa1",
    ]
    for name in names:
        if name in (KEY, "sa1_code"):
            continue
        cell = cells.get(name, {})
        lines += [f"  - name: {name}", f"    title: {quote(cell.get('long_name') or name)}"]
        if heading := cell.get("column_heading"):
            lines.append(f"    description: {quote(heading)}")
    return "\n".join(lines) + "\n"


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def main() -> None:
    parquets = sorted(CENSUS.glob("g*.parquet"))
    if not parquets:
        sys.exit(f"{CENSUS} に表の Parquet が無い。先に main.fetch() を実行する")
    tables = {t["table_id"].lower(): t for t in read_ndjson(CENSUS / "tables.ndjson")}
    cells = read_ndjson(CENSUS / "cells.ndjson")
    for stale in [*MODELS.glob("*/*_g[0-9]*.sql"), *MODELS.glob("mart/*_g[0-9]*.fdl.yml")]:
        stale.unlink()
    for parquet in parquets:
        table = parquet.stem
        by_name = {c["short_name"]: c for c in cells if (c.get("table_id") or "").lower() == table}
        write(MODELS / "raw" / f"raw_census_{table}.sql", raw_sql(table))
        write(MODELS / "stg" / f"stg_census_{table}.sql", stg_sql(table))
        write(MODELS / "mart" / f"census_2021_{table}.sql", mart_sql(table))
        write(
            MODELS / "mart" / f"census_2021_{table}.fdl.yml",
            tabledoc(table, tables.get(table, {}), columns(parquet), by_name),
        )
    print(f"{len(parquets)} 個の表のモデルを書いた")


if __name__ == "__main__":
    main()
