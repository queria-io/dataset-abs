"""オーストラリア統計局（ABS）の ASGS 第 3 版の境界と、2021 年国勢調査の SA1 別集計を取り込む。

1. ASGS 第 3 版の主構造（Main Structure）の GeoPackage（GDA2020、約 500MB の zip）を取り、
   使う層を 1 層 1 Parquet にする（形は WKB）
2. 国勢調査のページから General Community Profile（GCP）DataPack の SA1・全国の zip（約 365MB）の URL を探して取り、
   表ごとに分かれた CSV（G04A・G04B など）を SA1 コードでつないで 1 表 1 Parquet にする
3. DataPack の Metadata の xlsx から、表の名前と列（セル）の説明を ndjson に書く
4. 取得の記録を data/abs/source_file.ndjson に書く

出力: data/abs/asgs/<層>.parquet、data/abs/census/<表>.parquet、data/abs/census/tables.ndjson、
data/abs/census/cells.ndjson、data/abs/source_file.ndjson

データソース（どちらも CC BY 4.0、Australian Bureau of Statistics）:
- ASGS Edition 3 digital boundary files
- 2021 Census General Community Profile DataPack
"""

import json
import logging
import re
import shutil
import zipfile
from collections import defaultdict
from pathlib import Path

import duckdb
import openpyxl

from shared.fetch import fetch, fetch_file, replacing, write_atomic

logger = logging.getLogger("pipelines")

USER_AGENT = "dataset-abs (+https://github.com/queria-io/dataset-abs)"
ASGS_PAGE = (
    "https://www.abs.gov.au/statistics/standards/australian-statistical-geography-standard-asgs/"
    "edition-3-july-2021-june-2026/access-and-downloads/digital-boundary-files"
)
ASGS_URL = f"{ASGS_PAGE}/ASGS_2021_MAIN_STRUCTURE_GPKG_GDA2020.zip"
DATAPACKS_PAGE = "https://www.abs.gov.au/census/find-census-data/datapacks"
# ページから見つからないときに試す URL
DATAPACK_FALLBACK = f"{DATAPACKS_PAGE}/download/2021_GCP_SA1_for_AUS_short-header.zip"
OUT = Path("data/abs")
ASGS_DIR = OUT / "asgs"
CENSUS_DIR = OUT / "census"
SOURCE_FILES = OUT / "source_file.ndjson"
# 取り込む層（接頭辞）。層の名前は <接頭辞>_2021_AUST_GDA2020
LAYERS = ["MB", "SA1", "SA2", "SA3", "SA4", "GCCSA", "STE"]
CENSUS_CSV = re.compile(r"2021Census_(G\d+)([A-Z]?)_AUS[T]?_SA1\.csv$", re.I)
SA1_KEY = "SA1_CODE_2021"


def download_all() -> None:
    records = {"asgs": download_asgs(), "census_gcp": download_census()}
    lines = "".join(json.dumps(records[f], ensure_ascii=False) + "\n" for f in sorted(records))
    write_atomic(SOURCE_FILES, lines.encode())


# ASGS


def layer_for(prefix: str, layers: list[str]) -> str:
    matches = [layer for layer in layers if layer.upper().startswith(f"{prefix}_2021_AUST")]
    if len(matches) != 1:
        raise RuntimeError(f"{prefix} の層が 1 つに決まらない: {matches}（層: {layers}）")
    return matches[0]


def download_asgs() -> dict:
    zip_path = OUT / "raw" / "asgs.zip"
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    record = fetch_file(ASGS_URL, zip_path, user_agent=USER_AGENT, timeout=1800)
    with zipfile.ZipFile(zip_path) as archive:
        members = [m for m in archive.namelist() if m.lower().endswith(".gpkg")]
        if len(members) != 1:
            raise RuntimeError(f"zip の中の GeoPackage が 1 つでない: {archive.namelist()}")
        gpkg = OUT / "raw" / Path(members[0]).name
        with archive.open(members[0]) as source, gpkg.open("wb") as sink:
            shutil.copyfileobj(source, sink, 1 << 20)
    zip_path.unlink()
    convert_layers(gpkg)
    gpkg.unlink()
    return {
        "file": "asgs",
        **record,
        "title": "ASGS Edition 3 Main Structure digital boundaries (GeoPackage, GDA2020)",
        "page_url": ASGS_PAGE,
    }


def convert_layers(gpkg: Path) -> None:
    con = duckdb.connect()
    con.execute("INSTALL spatial; LOAD spatial")
    layers = [row[0] for row in con.execute("SELECT unnest(layers).name FROM st_read_meta(?)", [str(gpkg)]).fetchall()]
    logger.info(f"ASGS の層: {layers}")
    if ASGS_DIR.exists():
        shutil.rmtree(ASGS_DIR)
    ASGS_DIR.mkdir(parents=True)
    for prefix in LAYERS:
        layer = layer_for(prefix, layers)
        source = f"st_read('{gpkg}', layer => '{layer}')"
        columns = [c[0] for c in con.execute(f"DESCRIBE SELECT * FROM {source}").fetchall()]
        logger.info(f"  {layer}: {'|'.join(columns)}")
        geometry = next(c for c in columns if c.lower() in ("geom", "geometry", "shape"))
        out = ASGS_DIR / f"{prefix.lower()}.parquet"
        with replacing(out) as partial:
            con.execute(
                f"""
                COPY (SELECT * EXCLUDE ("{geometry}"), st_aswkb("{geometry}") AS geometry FROM {source})
                TO '{partial}' (FORMAT parquet, COMPRESSION zstd)
                """
            )
        rows = con.execute(f"SELECT count(*) FROM '{out}'").fetchone()[0]
        logger.info(f"    {rows:,} 行")


# 国勢調査


def datapack_url(page: str) -> str:
    """DataPack のページから、GCP の SA1・全国の zip（short header があればそれ）の URL を探す。"""
    hrefs = re.findall(r'href="([^"]+\.zip)"', page)
    candidates = [h for h in hrefs if re.search(r"2021_GCP_SA1_for_AUS", h, re.I)]
    short = [h for h in candidates if "short" in h.lower()]
    chosen = (short or candidates or [DATAPACK_FALLBACK])[0]
    return chosen if chosen.startswith("http") else f"https://www.abs.gov.au{chosen}"


def group_parts(names: list[str]) -> dict[str, list[str]]:
    """CSV を表ごとにまとめる。G04A と G04B は G04 になる。"""
    groups = defaultdict(list)
    for name in names:
        if match := CENSUS_CSV.search(name.rsplit("/", 1)[-1]):
            groups[match[1].upper()].append(name)
    return {table: sorted(parts) for table, parts in sorted(groups.items())}


def download_census() -> dict:
    url = datapack_url(fetch(DATAPACKS_PAGE, user_agent=USER_AGENT).decode("utf-8", "replace"))
    logger.info(f"DataPack: {url}")
    zip_path = OUT / "raw" / "census_gcp.zip"
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    record = fetch_file(url, zip_path, user_agent=USER_AGENT, timeout=1800)
    if CENSUS_DIR.exists():
        shutil.rmtree(CENSUS_DIR)
    csv_dir = CENSUS_DIR / "csv"
    csv_dir.mkdir(parents=True)
    with zipfile.ZipFile(zip_path) as archive:
        names = archive.namelist()
        groups = group_parts(names)
        metadata = [n for n in names if n.lower().endswith(".xlsx") and "metadata" in n.lower()]
        logger.info(f"zip の中: {len(names)} 個、表 {len(groups)} 個、Metadata {metadata}")
        if not groups:
            raise RuntimeError(f"zip に SA1 の CSV が無い: {names[:20]}")
        for member in [m for parts in groups.values() for m in parts] + metadata:
            with archive.open(member) as source, (csv_dir / Path(member).name).open("wb") as sink:
                shutil.copyfileobj(source, sink, 1 << 20)
    zip_path.unlink()
    for table, parts in groups.items():
        merge_parts(table, [csv_dir / Path(p).name for p in parts])
    write_metadata([csv_dir / Path(m).name for m in metadata])
    shutil.rmtree(csv_dir)
    return {
        "file": "census_gcp",
        **record,
        "title": "2021 Census General Community Profile DataPack, SA1, Australia",
        "page_url": DATAPACKS_PAGE,
    }


def merge_parts(table: str, parts: list[Path]) -> None:
    """表の CSV（分かれていれば全部）を SA1 コードでつなぎ、1 つの Parquet にする。"""
    con = duckdb.connect()
    reads = [f"read_csv('{p}', header = true, types = {{'{SA1_KEY}': 'VARCHAR'}})" for p in parts]
    joined = " JOIN ".join(f"{r} AS p{i}" if i == 0 else f"{r} AS p{i} USING ({SA1_KEY})" for i, r in enumerate(reads))
    out = CENSUS_DIR / f"{table.lower()}.parquet"
    with replacing(out) as partial:
        con.execute(f"COPY (SELECT * FROM {joined} ORDER BY {SA1_KEY}) TO '{partial}' (FORMAT parquet, COMPRESSION zstd)")
    rows, columns = con.execute(f"SELECT count(*), (SELECT count(*) FROM (DESCRIBE SELECT * FROM '{out}')) FROM '{out}'").fetchone()
    logger.info(f"  {table}: {len(parts)} 個の CSV、{rows:,} 行、{columns} 列")


# Metadata


def squash(text) -> str:
    """見出しを比べるための形。2021 年の Metadata は「DataPackfile」のように空白を詰めた見出しがある。"""
    return "".join(str(text).split()).lower()


def header_row(rows: list[tuple], wanted: list[str]) -> int | None:
    """wanted の語をすべて含む最初の行の位置。無ければ None。"""
    for i, row in enumerate(rows):
        cells = [squash(c) for c in row if c is not None]
        if all(any(squash(w) in c for c in cells) for w in wanted):
            return i
    return None


def sheet_records(sheet, wanted: list[str]) -> list[dict]:
    rows = list(sheet.iter_rows(values_only=True))
    start = header_row(rows, wanted)
    if start is None:
        logger.info(f"    {wanted} の見出しの行が無い。先頭の行: {rows[:6]}")
        return []
    names = [str(c).strip() if c is not None else "" for c in rows[start]]
    return [
        {name: (str(value).strip() if value is not None else None) for name, value in zip(names, row) if name}
        for row in rows[start + 1 :]
        if any(v is not None for v in row)
    ]


def pick(record: dict, *words: str) -> str | None:
    """見出しに words をすべて含む列の値。"""
    for name, value in record.items():
        if all(squash(w) in squash(name) for w in words):
            return value
    return None


def write_metadata(paths: list[Path]) -> None:
    tables, cells = [], []
    for path in paths:
        book = openpyxl.load_workbook(path, read_only=True)
        for sheet in book.worksheets:
            logger.info(f"  {path.name} / {sheet.title}")
            title = sheet.title.lower()
            if "cell" in title:
                for r in sheet_records(sheet, ["short", "long"]):
                    cells.append(
                        {
                            "table_id": table_id(pick(r, "datapack") or pick(r, "profile") or ""),
                            "short_name": pick(r, "short"),
                            "long_name": pick(r, "long"),
                            "profile_table": pick(r, "profile"),
                            "column_heading": pick(r, "column", "heading"),
                        }
                    )
            elif "table" in title:
                for r in sheet_records(sheet, ["table number", "table name"]):
                    tables.append(
                        {
                            "table_id": table_id(pick(r, "table number") or ""),
                            "table_name": pick(r, "table name"),
                            "population": pick(r, "population"),
                        }
                    )
    if not cells:
        raise RuntimeError(f"Metadata からセルの説明を読めなかった: {[p.name for p in paths]}")
    logger.info(f"  セルの説明の例: {cells[0]}")
    if tables:
        logger.info(f"  表の例: {tables[0]}")
    write_ndjson(CENSUS_DIR / "tables.ndjson", [t for t in tables if t["table_id"]])
    write_ndjson(CENSUS_DIR / "cells.ndjson", [c for c in cells if c["short_name"]])


def table_id(text: str) -> str | None:
    """「G04B」「2021Census_G04B_AUST_SA1」のような文字列から表（G04）を取り出す。"""
    match = re.search(r"\bG(\d+)", text.replace("_", " "), re.I) if text else None
    return f"G{int(match[1]):02d}" if match else None


def write_ndjson(path: Path, rows: list[dict]) -> None:
    write_atomic(path, "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    logger.info(f"  {path.name}: {len(rows)} 行")

