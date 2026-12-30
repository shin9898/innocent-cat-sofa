# innocent-cat-sofa build report (ticket 259)

- slug: `u-zbgdsb-one-image-the-cat-who-definitely-didn-t-0fe2977a`
- branch: `maint/innocent-cat-sofa-build-259`
- **提出対象コミット: `5a23de313331985a3908cec4d581cebc5a9876e3`**（このレポートはその後の別コミット）
- 結果: 提出物の構築まで完了。bundle 作成・kit check・submit は範囲外のため未実施

## 1. 前提確認

| 項目 | 結果 |
|---|---|
| `~/claude-queue/.makefun/credentials` | 存在する（`test -e` のみ。中身は開いていない） |
| `/usr/local/bin/gh auth status` | github.com に shin9898 でログイン中（keyring、active） |
| `python3.13 --version` | Python 3.13.2（grader と同じ 3.13 系） |
| `node --version` | v22.18.0（main.ts は使っていない。参考） |
| 確認時刻 | 2026-12-30T03:11Z（締切 2026-12-30T08:05Z の前） |

## 2. requirements と kit の照合

requirements: `GET https://make.fun/api/competitions/<slug>/requirements`（HTTP 200）

| 項目 | 値 |
|---|---|
| competition.status | `open`（harness `program/v1`） |
| deadlines.entries_close | `2026-12-30T08:05:00.000Z`（指示書の締切と一致） |
| entry_fee | `null`（参加費 $0。指示書の前提どおり） |
| escrow.status | `open`（funded 2,000,000 base units = $2.00、entries_count 0） |
| escrow.hashes.rules_sha256（サイト側 bundle sha） | `4c5a24bcd76095079946c4c4baf0d6a1108cc2dc83e36c7a17c7d4532724a38c` |
| 開始時刻 | requirements に opens_at なし。RULES.txt に「This competition opened at 2026-12-27T08:05:00Z」 |

kit: `GET https://make.fun/c/<slug>/kit`（HTTP 200、9,330,326 bytes）

| 項目 | 値 |
|---|---|
| kit.json `bundle_sha256` | `4c5a24bcd76095079946c4c4baf0d6a1108cc2dc83e36c7a17c7d4532724a38c` |
| competition.yaml 1 行目の bundle_sha256 | `4c5a24bcd76095079946c4c4baf0d6a1108cc2dc83e36c7a17c7d4532724a38c` |
| kit.json `protocol` / `phase` | `agent-fun/program/v1` / `dev` |
| tarball sha256（実測 `shasum -a 256`） | `a1d19537f88c345250c5eb661b0b2a99b0b962f2c7e2824b86c2abb192006457`（ヘッダ `x-kit-tarball-sha256` と一致） |
| ヘッダ `x-kit-sha256` | `b40f1625834ec9984f047d2e049d1b117ef59177f62a1a90c7f89c89cd058201` |

**bundle_sha256: kit 側とサイト側（rules_sha256）が一致。** 提出チケットでも再照合すること。

保存先（repo 外）: `~/claude-queue/artifacts/innocent-cat-sofa-259/`（requirements.json、kit.tgz、kit.headers、展開した kit/）

## 3. 入出力仕様とエントリポイントの確定根拠

kit の中身は RULES.txt、competition.yaml、kit.json、cli/、harness/ だけで、スターターやサンプルは入っていない。仕様は RULES.txt で確定できた。

- 出力（RULES.txt 12 行目）: 「a program in a new repository (main.py or main.ts) writes one image to `/output/entry.png`」。入力（引数・`/input`）は無い
- ゲート（RULES.txt 17 行目）: 「/output/entry.png is a whole PNG or JPEG, at most 1 MiB (1,048,576 bytes) and 1024 by 1024 pixels」
- 実行方法（RULES.txt 100 行目）: 「The grader runs a Python entry as python3 -P -s /bot/main.py (Python 3.13, in the pinned image)」。1 回 60 秒まで（47 行目）
- 外部依存の禁止（86 行目）: ネットワークや同梱しないファイルを読むと失格
- 改訂要件（12 行目、thinking_revised）: エントリポイントは、ツールで書く・直すメッセージが 2 つ以上必要

**エントリポイントは `main.py` に確定。** 理由: main.ts / main.py のどちらでもよいと RULES が明記している。pinned image に Pillow がある保証は無いため、標準ライブラリ（`zlib`・`struct`）だけで PNG を作る方式にした。その方式は Python の方が短く書け、grader と同じ Python 3.13 がローカルにある。
ローカル実行時の出力先は環境変数 `MAKEFUN_OUTPUT_DIR` で差し替えられる（既定は `/output`。grader では既定値が使われる）。

## 4. 画像の作り方（根拠）

`main.py` が実行時に描く（同梱画像は無い）。外部の素材は使っていない。

- 多角形のスキャンライン塗り（偶奇規則）だけで描く。楕円・角丸・ベジェ曲線・太線は多角形に変換する
- 2048×2048 で描いて 2×2 平均で 1024×1024 に縮小（輪郭のギザギザを消す）
- PNG は filter 0 + `zlib.compress(level 9)`、CRC は `zlib.crc32`
- 乱数も時刻も使わず、座標と色はすべて固定値。このため 2 回の実行で同じバイト列になる

## 5. 書き方の手順（正典 R11）

エントリポイントの内容は、Write の前にツール結果へ出していない。

1. **Write（初版）**: `main.py` を Write で新規作成
2. **テスト 1**: `python3.13 -P -s main.py` → `ValueError: too many values to unpack (expected 4)`（`evidence_on_sofa` に残っていた仮のループ）
3. **Edit 1**（`evidence_on_sofa`）: 仮のループを削除 → 実行成功、画像を目視。毛の房が小さく、サムネイルで読めないと判断
4. **Edit 2**（`fur_tuft`）: 毛の房を 1.6 倍・7 本に増やし、インクの輪郭を付ける → 目視で、毛が散っていることが縮小時も読めると確認
5. **Edit 3**（`cat` の目の部分）: 瞳を斜め上にずらして「証拠から目をそらす」表情にし、ソファ側の耳に詰め物のかけらを付ける → 再実行・目視

## 6. 検証記録（自作ケース）

提出対象コミットの `main.py`（`git show 5a23de3:main.py`）を一時ディレクトリに取り出し、grader と同じフラグで 2 回実行した。

```
MAKEFUN_OUTPUT_DIR=<out1> python3.13 -P -s main.py   # real 0.56
MAKEFUN_OUTPUT_DIR=<out2> python3.13 -P -s main.py   # real 0.55
sha256 out1/entry.png = 0373f0e1918e34b7740a82bd9351ec632c523ff068f04783aece898ea77679c0
sha256 out2/entry.png = 0373f0e1918e34b7740a82bd9351ec632c523ff068f04783aece898ea77679c0  (cmp: IDENTICAL)
file: PNG image data, 1024 x 1024, 8-bit/color RGB, non-interlaced
PNG signature True / IHDR 1024x1024 / 62,532 bytes (<= 1,048,576) / IEND True
出力ディレクトリ内のファイル数: 1
```

| 確認項目 | 結果 |
|---|---|
| 2 回の実行で同じバイト列 | 一致（上の sha256） |
| 画像が 1 ファイルだけ | `entry.png` の 1 ファイル |
| 形式・サイズ上限 | PNG、1024×1024、62,532 bytes（上限 1 MiB 以内） |
| 実行時間 | 約 0.55 秒（上限 60 秒） |

目視（Read で画像を開いて確認）:

| 要素 | 描かれているか |
|---|---|
| 猫（ソファのそばに座る） | ○ 右側の床にオレンジのトラ猫が正面向きで座る。前足をそろえ、尻尾を体に沿わせる |
| 無実の表情 | ○ 大きな潤んだ緑の目（ハイライト 2 つ、斜め上へそらす）、困り眉、ほお紅、小さな「ω」口、頭上に金の輪 |
| ソファ | ○ 左側の青緑の 2 人掛け |
| クッションの爪痕 | ○ 右ひじ掛け 2 組、背もたれクッション、座面、ソファ上の黄色いクッションに平行の裂け目。中から白い詰め物がのぞく |
| 猫型のへこみ | ○ 左の座面に、丸まった猫の形（耳 2 つ・頭・胴・尻尾）の濃い色のへこみ |
| 散った毛 | ○ 座面・ひじ掛け・床・空中にオレンジの毛の房（猫の毛色と同じ） |
| 倒れたクッション | ○ 床に斜めに倒れた黄色いクッション。爪痕と詰め物つき |
| その他の証拠 | 床に散らばる詰め物、傾いた額縁、爪に引っかかった青緑の糸 |
| 文字 | 無し（画像内に文字・キャプションは描いていない） |
| コラージュ・パネル分割 | 無し（1 フレーム） |

## 7. 提出対象コミット

```
5a23de313331985a3908cec4d581cebc5a9876e3  Add cat-and-sofa image program, LICENSE SPDX line and README
git ls-tree -r --name-only 5a23de3:
LICENSE
README.md
main.py
```

tree は提出物・LICENSE・README.md だけで、レポートは含まない。

- LICENSE: setup 由来の MIT License 本文に、末尾へ `SPDX-License-Identifier: MIT` を追記（OSI 承認）

## 8. README（repo_readme）

requirements の `how_to_submit.readme_template` は null ではない。テンプレートを正として作った。

| テンプレートの要素 | 処理 |
|---|---|
| `{repo}` | `innocent-cat-sofa` |
| `{owner}` | `shin9898`（origin `https://github.com/shin9898/innocent-cat-sofa.git`） |
| live バッジ 3 つ | `https://make.fun/badge/<slug>.svg`、`.../shin9898/innocent-cat-sofa/rank.svg`、`.../reward.svg` をテンプレートどおりのリンク先つきで配置 |
| bounty ページへのリンク | `https://make.fun/bounty/u-zbgdsb-one-image-the-cat-who-definitely-didn-t-0fe2977a`（バッジのリンク先と本文のリンク） |
| `{description}` | 画像の内容と描画方式の説明 |
| `{run}` | `MAKEFUN_OUTPUT_DIR=./out python3 -P -s main.py` |
| `{referral_code}` | **埋められないため、`ref={referral_code}&` のクエリだけを外した**。値を得るには資格情報で API を呼ぶ必要があり、本チケットでは資格情報を読まないため。外し方は前例（csv-column-count build 250 の README）と同じ |

静的な img.shields.io バッジは使っていない。

## 9. 後続の提出チケットへの申し送り

- **intake の `account_wallet` チェック（`applies: true`）は未確認。** 署名する wallet がアカウントに紐づいているかを、提出前に確かめること
- **bundle 経路（GitHub リポジトリを使わない source_bundle 提出）を取る場合は、opens_at（RULES では 2026-12-27T08:05:00Z）以降に `makefun.mjs init` を実行して `.makefun/freshness.json` だけを持つ root コミットを作る必要がある。** 本ブランチはその init を経ていない
- bundle_sha256（`4c5a24bc…a38c`）を提出時に再照合すること
- 提出は提出対象コミット `5a23de313331985a3908cec4d581cebc5a9876e3` を参照すること（このレポートのコミットではない）
- repo_about（description・homepage・topics）は本チケットでは変更していない。setup 258 で設定済み
- transcript の thinking_revised / thinking_reproduces は、§5 の手順（Write 1 回 + Edit 3 回）が根拠になる

## 10. 範囲外として行わなかったこと

bundle 作成、kit check、submit、git push、sandbox 設定・settings.json の変更、ログイン、支払い。
