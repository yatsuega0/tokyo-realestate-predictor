# 実装課題管理
最終更新: 2026-05-27

> **スコープ**: このファイルは **推論アプリ（このリポジトリ）の実装上の問題・残タスク** を管理する。
> モデル構築・学習パイプラインの課題はスコープ外。

---

## ISSUE-001: テストコードが未作成（predict.py）
- ステータス: Resolved
- 重大度: Medium
- 対象ファイル: tests/test_predict.py
- 発見日: 2026-05-18
- 解決日: 2026-05-20

### 内容
`src/predict.py` に対応する単体テストが未作成。

### 影響
- リグレッションを検知できない。
- 前処理・未知ラベル処理・推論結果の妥当性を自動で保証できない。

### 対応方針
- `tests/conftest.py`（共通fixture）と `tests/test_predict.py` を作成する。
- テスト対象: `load_model`, `preprocess`（正常系・必須カラム不足・未知ラベル）, `predict`（出力カラム・件数・値域）。

---

## ISSUE-002: テストコードが未作成（visualize.py）
- ステータス: Resolved
- 重大度: Low
- 対象ファイル: tests/test_visualize.py
- 発見日: 2026-05-18
- 解決日: 2026-05-20

### 内容
`src/visualize.py` に対応する単体テストが未作成。

### 影響
- グラフ関数のシグネチャ変更やFigure構造の破壊を検知できない。

### 対応方針
- `tests/test_visualize.py` を作成する。
- テスト対象: 各グラフ関数が `plotly.graph_objects.Figure` を返すことの確認、空DataFrameへの耐性確認。

---

## ISSUE-003: 予測結果の検証機能が未実装
- ステータス: Resolved
- 重大度: Low
- 対象ファイル: src/evaluate.py（新規）, src/visualize.py, src/app.py
- 発見日: 2026-05-20
- 解決日: 2026-05-27

### 内容
2025年の不動産取引データには実際の成約価格（正解データ）が存在するため、モデルの予測値と実績値を比較・評価する検証機能が未実装。
具体的には以下が考えられる。
- 予測値と実績値の誤差指標（MAE, RMSE, MAPE 等）の算出
- 散布図（予測値 vs 実績値）や残差プロットによる可視化
- Streamlit UI 上での検証レポート表示、その結果をCSV（またはExcel）にダウンロード

### 影響
- モデルの汎化性能を定量的に把握できない。
- 運用中の精度劣化（ドリフト）を検知できない。

### 対応方針
- `src/evaluate.py` を新規作成し、実績値カラムを受け取り誤差指標（MAE, RMSE, MAPE 等）を返す関数を実装する。
- `src/visualize.py` に予測 vs 実績の散布図・残差プロットを追加する。
- `src/app.py` に検証モードの UI（実績カラム選択 → 指標表示 → グラフ表示）を追加する。
- 対応するテストを `tests/test_evaluate.py`, `tests/test_visualize.py` に追加する。

---