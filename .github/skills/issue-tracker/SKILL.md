---
name: issue-tracker
description: |
  実装上の課題をdocs/issues.mdに記録・更新・整理する。
  Use when: 課題を追加・更新をして。課題一覧を整理して。実装の問題点を記録して。
---

# 記載フォーマット

docs/issues.md は以下の形式で管理する。

ヘッダー:
```
# 実装課題管理
最終更新: YYYY-MM-DD
```

課題の記載形式:
```
## ISSUE-XXX: 課題タイトル
- ステータス: Open / In Progress / Resolved
- 重大度: High / Medium / Low
- 対象ファイル: src/xxx.py
- 発見日: YYYY-MM-DD
- 解決日: YYYY-MM-DD（未解決の場合は空欄）
### 内容
課題の具体的な説明
### 影響
この課題が放置された場合に起こりうる問題
### 対応方針
解決に向けた方針や修正案
```

# 更新手順

1. docs/issues.md を読み込み、現在の課題一覧と最新のISSUE番号を把握する
2. 新規追加の場合、ISSUE番号を連番で採番する
3. ステータス変更の場合、該当課題のステータスと解決日を更新する
4. 最終更新日を当日日付に更新する
5. 課題はステータス順（Open → In Progress → Resolved）、次に重大度順（High → Medium → Low）で並べる

# Output Format

課題追加時:
```
ISSUE-XXX を追加しました: [課題タイトル]（重大度: High/Medium/Low）
```

課題更新時:
```
ISSUE-XXX のステータスを [旧ステータス] → [新ステータス] に更新しました
```

一覧整理時:
```
課題サマリー:
- Open: X件（High: X, Medium: X, Low: X）
- In Progress: X件
- Resolved: X件
```