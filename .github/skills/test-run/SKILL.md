---
name: test-run
description: |
  Executes pytest and reports coverage for this project.
  Use when: running tests, checking test coverage, diagnosing test failures.
---

## 適用範囲

### 対象
- tests/ 配下の全テスト実行
- src/predict.py, src/visualize.py のカバレッジ確認
- テスト失敗時の原因調査

### 対象外
- テストコードの新規作成（→ test-writer agent を使用）
- src/ のプロダクションコード修正

## 手順

1. 全テスト実行: `uv run pytest tests/ -v`
2. 全pass時、カバレッジ確認: `uv run pytest tests/ --cov=src --cov-report=term-missing`
3. 結果をユーザーに報告（pass数、fail数、カバレッジ率）

## カバレッジ基準

- src/predict.py: 80%以上
- src/visualize.py: 70%以上
- 未カバレッジ行に正常系の主要パスが含まれていないこと

## テスト失敗時の原因調査

失敗テストを単体で再実行して原因を特定する:
`uv run pytest tests/<ファイル>::<テスト名> -v --tb=long`

よくある原因と対処:

| エラー | 原因 | 対処 |
|--------|------|------|
| ImportError | 依存パッケージ不足 | `uv sync` で再インストール |
| FileNotFoundError（pkl） | モデルファイル未配置 | `models/tokyo_realestate_model.pkl` の存在確認 |
| ValueError（カラム不足） | fixtureとモデルの不整合 | `tests/conftest.py` のカラム定義を `all_features` と照合 |
| AssertionError（予測値） | 前処理の不一致 | `src/predict.py` と `train_model.py` の前処理を照合 |

原因特定後、修正案を提示し、全テスト再実行で他への影響がないことを確認する。