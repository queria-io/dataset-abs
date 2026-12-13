# ビルドと更新

データセットの概要は [README.md](README.md) にあります。ここにはこのリポジトリでデータセットをビルド・更新する手順を書きます。

## 仕組み

1. `pipelines/abs.py` が ASGS 第 3 版の主構造の GeoPackage（GDA2020）を取り、メッシュブロック・SA1〜SA4・GCCSA・州の層を `data/abs/asgs/<層>.parquet` にする（形は WKB）。層の名前と列はログに出る
2. 同じスクリプトが DataPack のページから GCP の SA1・全国の zip の URL を探して取り、表ごとに分かれた CSV（G04A・G04B など）を SA1 コードでつないで `data/abs/census/<表>.parquet` にする。Metadata の xlsx から表と列の説明を `tables.ndjson`・`cells.ndjson` に書く
3. dbt が `models/asgs/` と `models/census_2021/` の raw → stg → mart でテーブルを作る

国勢調査の表ごとのモデルと説明（`models/census_2021/*/*_g[0-9]*`）は `tools/generate_census.py` が作る。手で直さず、DataPack が変わったら作り直してコミットする。

```bash
uv run python -c "import main; main.fetch()"
uv run python tools/generate_census.py
```

原典は 2021 年国勢調査と ASGS 第 3 版で、もう変わらない。定期実行はせず、main への push と手動の実行だけで公開する。2026 年国勢調査と ASGS 第 4 版は、別のスキーマ（`census_2026`、`asgs` の版違い）として足す。

## 動かす

```bash
git clone https://github.com/queria-io/dataset-shared.git shared
uv sync
uv run --group dev pytest
uv run python -c "import main; main.fetch()"
uv run dbt build --profiles-dir ci   # 公開しないビルド
scripts/build.sh                     # ビルドして Queria に公開する
```

## ライセンス

ABS のデータは CC BY 4.0。README.md の帰属表示を消さないこと。tabledoc のコード体系 `au.mb`・`au.sa1`〜`au.sa4`・`au.state` は tabledoc の PR で足した。
