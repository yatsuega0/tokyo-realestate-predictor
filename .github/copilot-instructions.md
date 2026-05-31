# Copilot Instructions

## プロジェクト概要

東京都の不動産取引データをもとに、取引価格を予測するStreamlitデモアプリケーション。
ユーザーがCSVをアップロードすると、学習済みLightGBMモデルで価格を予測し、結果のダウンロードや可視化を行う。

## 技術スタック

- Python 3.12
- パッケージ管理: uv（`uv sync` で依存解決）
- Webフレームワーク: Streamlit
- MLモデル: LightGBM（pickle形式で保存済み）
- グラフ: Plotly（日本語フォント問題を避けるため、matplotlibは使わない）
- リンター: ruff
- テスト: pytest

## ディレクトリ構成と責務

```text
tokyo-realestate-predictor/
├── pyproject.toml
├── README.md
├── models/
│   └── tokyo_realestate_model.pkl  # 学習済みモデル（Git LFS管理）
├── src/
│   ├── app.py                      # Streamlit UI。ロジックは書かずpredict/visualize/evaluateに委譲
│   ├── predict.py                  # モデル読み込み、前処理、推論
│   ├── visualize.py                # Plotlyによるグラフ描画
│   └── evaluate.py                 # 正解CSV読み込み、予測結果との結合、誤差指標（MAE/RMSE/MAPE）算出
├── tests/
│   ├── conftest.py                 # 共通fixture
│   ├── test_predict.py
│   ├── test_visualize.py
│   └── test_evaluate.py
└── data/
    └── Tokyo_2025Q1_2025Q4.csv     # 動作確認用データ
```

## モデル仕様

`models/tokyo_realestate_model.pkl` はpickle形式のdictで、以下のキーを持つ。

| キー | 型 | 説明 |
|------|-----|------|
| model | LGBMRegressor | 学習済みモデル本体 |
| label_encoders | dict[str, LabelEncoder] | カテゴリ変数のエンコーダ群 |
| cat_features | list[str] | 元のカテゴリカラム名 |
| num_features | list[str] | 数値カラム名 |
| all_features | list[str] | モデル入力の全特徴量名（順序が重要） |
| encoded_cat_features | list[str] | エンコード後のカテゴリカラム名 |

予測の流れ: 入力CSV → 前処理 → log1p空間で推論 → expm1で円単位に逆変換 → int型にキャスト


## テスト方針

- フレームワーク: pytest
- テスト関数名: `test_<対象関数>_<条件>`（例: `test_preprocess_missing_columns`）
- fixtureは `tests/conftest.py` に集約する
- 新機能追加時は必ず対応するテストを書く
- テスト間の実行順序に依存しないこと

## docs/issues.md の管理

- `docs/issues.md` のスコープは **「実装上の問題」と「残タスク」の両方** を含む
- 実装作業の完了後は、以下をすべて `docs/issues.md` に記録すること：
  - 実装中に発見したバグ・技術的問題
  - 今回の作業では対応しなかった残タスク（テスト未作成・機能未実装など）
  - 設計上の疑問点・改善候補
- ユーザーに明示的に依頼されなくても、上記の記録は実装作業の一部として必ず行うこと
- フォーマットと手順は `.github/skills/issue-tracker/SKILL.md` に従うこと

## 禁止事項

- `print()` をデバッグ目的でコミットしない（`logging` を使う）
- ファイルパスをハードコードしない（定数または引数で管理する）
- `pickle.load` を外部からアップロードされたファイルに対して使わない（モデルは内部リソースのみ）
- `except:` や `except Exception:` を安易に使わない（具体的な例外をキャッチする）
- `@st.cache_resource` / `@st.cache_data` を使わずに重い処理を毎回実行しない

## Git運用

- コミットメッセージ: 日本語、動詞始まり（例:「予測ロジックの未知ラベル対応を追加」）
- モデルファイル（*.pkl）はGit LFS管理とする
- `.streamlit/secrets.toml` はコミットしない