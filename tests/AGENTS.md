---
name: tests/ ディレクトリ作業ルール
description: tests/ 配下のファイルの責務分担と実装指示
---

# tests/ ディレクトリ作業ルール

## テスト対象
- src/predict.py
- src/visualize.py
- src/evaluate.py
- src/app.py はテスト対象外（Streamlit UIは手動確認）

## テスト構成
- tests/test_predict.py: 予測ロジックのテスト
- tests/test_visualize.py: グラフ描画のテスト
- tests/test_evaluate.py: 評価ロジックのテスト（load_ground_truth / merge_predictions / compute_metrics）

## 参照先
- テストの実行・カバレッジ確認手順: `.github/skills/test-run/SKILL.md`
- テストコード生成の観点・ケース設計: `.github/.agents/test-writer.agent.md`
- 予測ロジックの仕様（関数シグネチャ・前処理・逆変換）: `src/AGENTS.md`
- Pythonコーディング規約: `.github/instructions/python.instructions.md`

## このディレクトリ固有のルール
- テスト用データはテストファイル内で生成し、外部ファイルに依存しない
- モデルファイル（pkl）への依存はfixture関数に限定する
- テスト間の実行順序に依存しない
- テスト関数名: `test_<関数名>_<テスト条件>`