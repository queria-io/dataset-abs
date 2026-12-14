"""オーストラリア統計局（ABS）の ASGS 境界と 2021 年国勢調査のデータパイプライン。

1. abs: ASGS の GeoPackage と国勢調査の DataPack を取得して data/abs/ に書く
2. dbt: dbt ビルド
"""

import logging

from dbt.cli.main import dbtRunner

from pipelines import abs as abs_pipeline

# dbt を import するとログの設定が先にされるので、force で上書きする
logging.basicConfig(level=logging.INFO, format="%(message)s", force=True)


def dbt_build():
    dbt = dbtRunner()
    for command in (["deps"], ["build"], ["docs", "generate"]):
        if not dbt.invoke(command).success:
            raise SystemExit(f"dbt {' '.join(command)} failed")


def fetch():
    abs_pipeline.download_all()


def main():
    fetch()
    dbt_build()


if __name__ == "__main__":
    main()
