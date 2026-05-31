"""テスト共通fixture。

モデルartifactのロードおよびテスト用DataFrameの生成を一元管理する。
モデルファイル（pkl）への依存はこのファイルのfixture関数に限定する。
"""

from pathlib import Path

import pandas as pd
import pytest

# モデルファイルのパス（リポジトリルートからの相対パス）
_MODEL_PATH = Path(__file__).parent.parent / "models" / "tokyo_realestate_model.pkl"

# テスト用の既知カテゴリ値（各LabelEncoderのclasses_に登録済みの値）
_KNOWN_CAT_VALUES: dict[str, str] = {
    "種類": "宅地(土地と建物)",
    "市区町村名": "世田谷区",
    "地区名": "ひばりが丘",
    "最寄駅：名称": "つつじケ丘",
    "建物の構造": "木造",
    "都市計画": "商業",
    "土地の形状": "ほぼ整形",
    "前面道路：方位": "北",
    "前面道路：種類": "公道",
}

# テスト用の数値カラム値
_SAMPLE_NUM_VALUES: dict[str, float | int] = {
    "面積（㎡）": 100.0,
    "延床面積（㎡）": 80.0,
    "建築年": 2000,
    "前面道路：幅員（ｍ）": 6.0,
    "建ぺい率（％）": 60,
    "容積率（％）": 200,
    "取引年": 2025,
    "取引四半期": 1,
    "戦前建築フラグ": 0,
    "最寄駅：距離（分）": 10,
}


@pytest.fixture(scope="session")
def artifact() -> dict:
    """学習済みモデルartifactを返すfixture。

    セッションスコープで一度だけロードし、テスト間でキャッシュする。
    """
    from predict import load_model

    return load_model(_MODEL_PATH)


@pytest.fixture
def sample_df() -> pd.DataFrame:
    """テスト用の小規模DataFrame（3行）を返すfixture。

    既知の正常値のみを含む。ID, 全カテゴリカラム, 全数値カラムを持つ。
    """
    rows = []
    for i in range(3):
        row: dict = {"ID": str(i + 1)}
        row.update(_KNOWN_CAT_VALUES)
        row.update(_SAMPLE_NUM_VALUES)
        rows.append(row)
    return pd.DataFrame(rows)
