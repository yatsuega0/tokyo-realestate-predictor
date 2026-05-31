---
name: src/ ディレクトリ作業ルール
description: src/ 配下のファイルの責務分担と実装指示
---

## モデル仕様

学習済みモデルは `models/tokyo_realestate_model.pkl` に格納されたdictで、以下のキーを持つ。

| キー | 型 | 説明 |
|------|-----|------|
| model | LGBMRegressor | 学習済みモデル本体 |
| label_encoders | dict[str, LabelEncoder] | カテゴリ変数のエンコーダ群 |
| cat_features | list[str] | 元のカテゴリカラム名 |
| num_features | list[str] | 数値カラム名 |
| all_features | list[str] | モデル入力の全特徴量名（順序が重要） |
| encoded_cat_features | list[str] | エンコード後のカテゴリカラム名 |

予測の流れ: 入力CSV（cp932） → 前処理 → log1p空間で推論 → expm1で円単位に逆変換 → int型にキャスト

## ファイル責務

| ファイル | 責務 | 依存先 |
|---------|------|--------|
| app.py | UIの構成と画面フロー制御のみ | predict.py, visualize.py, evaluate.py |
| predict.py | モデル読み込み、前処理、推論、円単位への逆変換 | models/*.pkl |
| visualize.py | Plotlyによるグラフ生成。各関数はPlotly Figureを返す | なし |
| evaluate.py | 実績CSVの読み込み、予測結果との結合、誤差指標（MAE/RMSE/MAPE）の算出 | なし |

app.py にビジネスロジックを書かない。predict.py と visualize.py に委譲する。

## predict.py の実装指示

- `load_model(model_path: Path) -> dict`: pklからモデルartifactを読み込む。`@st.cache_resource` で呼び出される前提。
- `preprocess(df: pd.DataFrame, artifact: dict) -> pd.DataFrame`: 入力DataFrameを前処理して特徴量行列を返す。
  - カテゴリ変数: `fillna('不明')` → LabelEncoderでエンコード
  - 未知ラベル: `artifact['label_encoders']` の `classes_` に存在しない値は「不明」にフォールバック
  - 数値変数: `pd.to_numeric(errors='coerce')`
  - 特徴量の順序: `artifact['all_features']` に従う
- `predict(df: pd.DataFrame, artifact: dict) -> pd.DataFrame`: 前処理→推論→逆変換の一連処理。出力は2カラム（ID, 予測価格）。
  - 逆変換: `np.expm1` で円単位に戻し、`int` にキャスト
- 入力CSVに必須カラムが不足している場合は `ValueError` を送出し、不足カラム名を含める

## visualize.py の実装指示

- 全関数は `pd.DataFrame` を受け取り、`plotly.graph_objects.Figure` を返す
- `plot_price_distribution(df: pd.DataFrame) -> Figure`: 予測価格のヒストグラム
- `plot_price_by_city(df: pd.DataFrame) -> Figure`: 市区町村名別の集計棒グラフ（平均・中央値・件数）
- `plot_price_boxplot_by_city(df: pd.DataFrame) -> Figure`: 市区町村名別の箱ひげ図
- 金額表示: カンマ区切り＋「円」表記
- 軸ラベル・タイトル: 日本語
- カテゴリ名が長くなる棒グラフ・箱ひげ図のx軸は `xaxis_tickangle=-45` で45度回転し、ラベルの重なりを防ぐ
- `plot_actual_vs_predicted(df: pd.DataFrame) -> Figure`: 予測値 vs 実績値の散布図。入力は `予測価格` と `取引価格（総額）` カラムを持つDataFrame。y=x の対角線（reference line）を追加する
- `plot_residuals(df: pd.DataFrame) -> Figure`: 残差プロット。x 軸=実現価格、y 軸=（予測価格 - 実現価格）。y=0 の水平線を追加する

## app.py の実装指示

- 画面フローの詳細は `streamlit.instructions.md` を参照する
- 処理中は `st.spinner` で待機表示

### 予測フロー（常に表示）
1. 入力CSV（cp932）をアップロード
2. バリデーション → 予測実行
3. 統計サマリーを `st.columns` + `st.metric` で横並び表示（予測件数、平均、中央値、最大、最小）
4. グラフ表示（ヒストグラム、市区町村別集計、箱ひげ図）
5. 予測結果CSV（ID, 予測価格）をダウンロードボタンで提供（utf-8-sig）

### 検証フロー（予測実行後のみ st.expander で表示）
- expander はデフォルトで折りたたみ（`expanded=False`）
- expander 内に正解CSV のアップロードウィジェットを配置する
- 正解CSVがアップロードされた場合のみ以下を実行する（ボタン不要・自動実行）
  1. `evaluate.load_ground_truth()` で正解CSVを読み込む
  2. `evaluate.merge_predictions()` で予測結果と inner join し、マッチ件数を表示する
  3. `evaluate.compute_metrics()` で誤差指標を算出し `st.metric` で縦並び表示（MAE, RMSE, MAPE）
  4. `visualize.plot_actual_vs_predicted()` と `visualize.plot_residuals()` でグラフ表示
  5. 評価結果CSV（ID, 予測価格, 取引価格（総額）, 残差, 残差率（%））をダウンロードボタンで提供（utf-8-sig）

#### 検証フロー ワークフロー図

```mermaid
flowchart TD
    A[予測完了] --> B["st.expander '精度を検証する'\n（折りたたみ・デフォルト非表示）"]
    B --> C[正解CSVアップロードウィジェット表示]
    C --> D{正解CSVが\nアップロードされた？}
    D -- No --> E[何も表示しない]
    D -- Yes --> F["evaluate.load_ground_truth()\ncp932で読み込み・カラムバリデーション"]
    F --> G{IDカラム・取引価格カラムあり？}
    G -- No --> H[st.error でエラー表示]
    G -- Yes --> I["evaluate.merge_predictions()\nIDでinner join"]
    I --> J["st.info でマッチ件数を表示\n例: マッチした件数: 1,234 件"]
    J --> K["evaluate.compute_metrics()\nMAE / RMSE / MAPE 算出"]
    K --> L["st.metric で縦並び表示\nMAE / RMSE / MAPE"]
    L --> M["visualize.plot_actual_vs_predicted()\n予測値 vs 実績値 散布図（y=x 対角線付き）"]
    M --> N["visualize.plot_residuals()\n残差プロット（y=0 水平線付き）"]
    N --> O["評価結果CSV ダウンロードボタン\nID, 予測価格, 取引価格（総額）, 残差, 残差率（%）\n（utf-8-sig）"]
```

## evaluate.py の実装指示

- `load_ground_truth(path: Path) -> pd.DataFrame`: cp932 エンコーディングでCSVを読み込む。`ID` カラムと `取引価格（総額）` カラムが存在しない場合は `ValueError` を送出する
- `merge_predictions(pred_df: pd.DataFrame, truth_df: pd.DataFrame) -> pd.DataFrame`: `ID` カラムで inner join する。戻り値は `ID`, `予測価格`, `取引価格（総額）` の3カラム
- `compute_metrics(y_true: pd.Series, y_pred: pd.Series) -> dict`: `{"MAE": float, "RMSE": float, "MAPE": float}` を返す。空 Series の場合は `ValueError` を送出する
  - MAE = mean(|y_true - y_pred|)
  - RMSE = sqrt(mean((y_true - y_pred)^2))
  - MAPE = mean(|y_true - y_pred| / y_true) * 100（単位: %）

## 共通ルール

- ログ出力は `logging` を使用する（`print()` 禁止）
- ファイルパスは `pathlib.Path` を使用する
- エラーハンドリングは具体的な例外をキャッチする（bare except禁止）
- python.instructions.md のルールはsrc配下の全ファイルに適用される