import json

import duckdb
import openpyxl
import pytest

from pipelines import abs as pipeline


def test_datapack_url_prefers_the_short_header_zip():
    page = (
        '<a href="/census/find-census-data/datapacks/download/2021_GCP_SA1_for_AUS_long-header.zip">x</a>'
        '<a href="/census/find-census-data/datapacks/download/2021_GCP_SA1_for_AUS_short-header.zip">x</a>'
        '<a href="/census/find-census-data/datapacks/download/2021_GCP_SA2_for_AUS_short-header.zip">x</a>'
    )
    assert pipeline.datapack_url(page) == (
        "https://www.abs.gov.au/census/find-census-data/datapacks/download/2021_GCP_SA1_for_AUS_short-header.zip"
    )


def test_datapack_url_falls_back_when_the_page_has_none():
    assert pipeline.datapack_url("<html></html>") == pipeline.DATAPACK_FALLBACK


def test_group_parts_joins_the_lettered_parts_of_a_table():
    names = [
        "2021 Census GCP Statistical Area 1 for AUS/2021Census_G01_AUST_SA1.csv",
        "2021 Census GCP Statistical Area 1 for AUS/2021Census_G04B_AUST_SA1.csv",
        "2021 Census GCP Statistical Area 1 for AUS/2021Census_G04A_AUST_SA1.csv",
        "Metadata/Metadata_2021_GCP_DataPack_R1_R2.xlsx",
        "2021Census_G01_AUST_SA2.csv",
    ]
    assert pipeline.group_parts(names) == {
        "G01": [names[0]],
        "G04": [names[2], names[1]],
    }


@pytest.mark.parametrize("text, expected", [("G04B", "G04"), ("2021Census_G4_AUST_SA1", "G04"), ("", None), ("none", None)])
def test_table_id(text, expected):
    assert pipeline.table_id(text) == expected


def test_layer_for():
    layers = ["MB_2021_AUST_GDA2020", "SA1_2021_AUST_GDA2020", "SA2_2021_AUST_GDA2020"]
    assert pipeline.layer_for("SA1", layers) == "SA1_2021_AUST_GDA2020"
    with pytest.raises(RuntimeError):
        pipeline.layer_for("STE", layers)


def test_merge_parts_joins_by_sa1(tmp_path, monkeypatch):
    monkeypatch.setattr(pipeline, "CENSUS_DIR", tmp_path)
    (tmp_path / "a.csv").write_text("SA1_CODE_2021,Tot_P_M\n10102100701,5\n10102100702,7\n")
    (tmp_path / "b.csv").write_text("SA1_CODE_2021,Tot_P_F\n10102100702,8\n10102100701,6\n")
    pipeline.merge_parts("G01", [tmp_path / "a.csv", tmp_path / "b.csv"])
    rows = duckdb.sql(f"SELECT * FROM '{tmp_path / 'g01.parquet'}'").fetchall()
    assert rows == [("10102100701", 5, 6), ("10102100702", 7, 8)]


def test_write_metadata_finds_the_header_rows(tmp_path, monkeypatch):
    monkeypatch.setattr(pipeline, "CENSUS_DIR", tmp_path)
    book = openpyxl.Workbook()
    tables = book.active
    tables.title = "Table Number, Name, Population"
    tables.append(["Australian Bureau of Statistics"])
    tables.append(["Table Number", "Table Name", "Table Population"])
    tables.append(["G01", "Selected Person Characteristics by Sex", "Persons"])
    cells = book.create_sheet("Cell Descriptors Information")
    cells.append(["Metadata for 2021 Census"])
    cells.append([None])
    cells.append(["Sequential", "Short", "Long", "DataPack file", "Profile table", "Column heading description in profile"])
    cells.append(["G1", "Tot_P_M", "Total_Persons_Males", "G01", "G01", "Males"])
    book.save(tmp_path / "Metadata.xlsx")
    pipeline.write_metadata([tmp_path / "Metadata.xlsx"])
    assert [json.loads(l) for l in (tmp_path / "tables.ndjson").read_text().splitlines()] == [
        {"table_id": "G01", "table_name": "Selected Person Characteristics by Sex", "population": "Persons"}
    ]
    assert [json.loads(l) for l in (tmp_path / "cells.ndjson").read_text().splitlines()] == [
        {
            "table_id": "G01",
            "short_name": "Tot_P_M",
            "long_name": "Total_Persons_Males",
            "profile_table": "G01",
            "column_heading": "Males",
        }
    ]


def test_write_metadata_reads_headers_without_spaces(tmp_path, monkeypatch):
    monkeypatch.setattr(pipeline, "CENSUS_DIR", tmp_path)
    book = openpyxl.Workbook()
    cells = book.active
    cells.title = "Cell Descriptors Information"
    cells.append(["Sequential", "Short", "Long", "DataPackfile", "Profiletable", "Columnheadingdescriptioninprofile"])
    cells.append(["G1", "Tot_P_M", "Total_Persons_Males", "G01", "G01", "Males"])
    other = book.create_sheet("Table Number, Name, Population")
    other.append(["something else"])
    book.save(tmp_path / "Metadata.xlsx")
    pipeline.write_metadata([tmp_path / "Metadata.xlsx"])
    rows = [json.loads(l) for l in (tmp_path / "cells.ndjson").read_text().splitlines()]
    assert rows[0]["table_id"] == "G01" and rows[0]["column_heading"] == "Males"
    assert (tmp_path / "tables.ndjson").read_text() == ""
