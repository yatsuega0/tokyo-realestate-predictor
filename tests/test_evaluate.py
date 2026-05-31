"""evaluate.py の単体テスト。

テスト対象:
- load_ground_truth: 正常系・必須カラム不足
- merge_predictions: 正常系・ID型不一致・共通IDなし
- compute_metrics: 正常系・空DataFrame・全実績ゼロ（MAPE=nan）
"""

import math
from pathlib import Path

import pandas as pd
import pytest

from evaluate import compute_metrics, load_ground_truth, merge_predictions


@pytest.fixture
def pred_df() -> pd.DataFrame:
    """テスト用予測結果DataFrame（ID: int型）。"""
    return pd.DataFrame(
        {
            "ID": [1, 2, 3],
            "予測価格": [30_000_000, 50_000_000, 40_000_000],
        }
    )


@pytest.fixture
def truth_df() -> pd.DataFrame:
    """テスト用正解データDataFrame（ID: int型）。"""
    return pd.DataFrame(
        {
            "ID": [1, 2, 3],
            "取引価格（総額）": [28_000_000, 55_000_000, 42_000_000],
        }
    )


class TestLoadGroundTruth:
    def test_load_ground_truth_normal(self, tmp_path: Path) -> None:
        """正常系: CSVを読み込んでID・取引価格（総額）の2カラムを返すこと。"""
        csv_content = "ID,取引価格（総額）\n1,30000000\n2,50000000\n"
        csv_path = tmp_path / "truth.csv"
        csv_path.write_bytes(csv_content.encode("cp932"))

        df = load_ground_truth(csv_path, encoding="cp932")

        assert list(df.columns) == ["ID", "取引価格（総額）"]
        assert len(df) == 2

    def test_load_ground_truth_missing_columns(self, tmp_path: Path) -> None:
        """異常系: 必須カラムが不足している場合はValueErrorを送出すること。"""
        csv_content = "ID,成約価格\n1,30000000\n"
        csv_path = tmp_path / "truth_bad.csv"
        csv_path.write_bytes(csv_content.encode("cp932"))

        with pytest.raises(ValueError, match="必須カラム"):
            load_ground_truth(csv_path, encoding="cp932")

    def test_load_ground_truth_extra_columns_are_dropped(self, tmp_path: Path) -> None:
        """正常系: 余分なカラムが含まれていてもID・取引価格（総額）のみを返すこと。"""
        csv_content = "ID,取引価格（総額）,その他\n1,30000000,foo\n"
        csv_path = tmp_path / "truth_extra.csv"
        csv_path.write_bytes(csv_content.encode("cp932"))

        df = load_ground_truth(csv_path, encoding="cp932")

        assert list(df.columns) == ["ID", "取引価格（総額）"]


class TestMergePredictions:
    def test_merge_predictions_normal(self, pred_df: pd.DataFrame, truth_df: pd.DataFrame) -> None:
        """正常系: IDで内部結合してID・予測価格・取引価格（総額）の3カラムを返すこと。"""
        merged = merge_predictions(pred_df, truth_df)

        assert list(merged.columns) == ["ID", "予測価格", "取引価格（総額）"]
        assert len(merged) == 3

    def test_merge_predictions_id_type_mismatch(self, truth_df: pd.DataFrame) -> None:
        """正常系: IDがstr型とint型で異なる場合でも正しく結合できること。"""
        pred_df_str = pd.DataFrame(
            {
                "ID": ["1", "2", "3"],
                "予測価格": [30_000_000, 50_000_000, 40_000_000],
            }
        )
        merged = merge_predictions(pred_df_str, truth_df)

        assert len(merged) == 3

    def test_merge_predictions_no_common_ids(self, pred_df: pd.DataFrame) -> None:
        """境界値: 共通するIDが存在しない場合は空のDataFrameを返すこと。"""
        truth_no_match = pd.DataFrame(
            {
                "ID": [99, 100, 101],
                "取引価格（総額）": [1_000_000, 2_000_000, 3_000_000],
            }
        )
        merged = merge_predictions(pred_df, truth_no_match)

        assert merged.empty

    def test_merge_predictions_partial_match(self, pred_df: pd.DataFrame) -> None:
        """正常系: 一部のIDのみ一致する場合、一致分だけを返すこと。"""
        truth_partial = pd.DataFrame(
            {
                "ID": [1, 2],
                "取引価格（総額）": [28_000_000, 55_000_000],
            }
        )
        merged = merge_predictions(pred_df, truth_partial)

        assert len(merged) == 2


class TestComputeMetrics:
    def test_compute_metrics_normal(self) -> None:
        """正常系: MAE/RMSE/MAPEが正しく計算されること。

        誤差が全て+10（一定）の場合:
          MAE = 10, RMSE = 10, MAPE = (10/100 + 10/200 + 10/300) / 3 * 100
        """
        merged = pd.DataFrame(
            {
                "予測価格": [110, 210, 310],
                "取引価格（総額）": [100, 200, 300],
            }
        )
        metrics = compute_metrics(merged)

        assert metrics["MAE"] == pytest.approx(10.0, abs=1e-6)
        assert metrics["RMSE"] == pytest.approx(10.0, abs=1e-6)
        assert "MAPE" in metrics
        assert metrics["MAPE"] > 0

    def test_compute_metrics_perfect_prediction(self) -> None:
        """境界値: 予測が完全に正確な場合はMAE/RMSE/MAPEが全て0になること。"""
        merged = pd.DataFrame(
            {
                "予測価格": [100, 200, 300],
                "取引価格（総額）": [100, 200, 300],
            }
        )
        metrics = compute_metrics(merged)

        assert metrics["MAE"] == pytest.approx(0.0, abs=1e-6)
        assert metrics["RMSE"] == pytest.approx(0.0, abs=1e-6)
        assert metrics["MAPE"] == pytest.approx(0.0, abs=1e-6)

    def test_compute_metrics_empty_df(self) -> None:
        """異常系: 空DataFrameの場合はValueErrorを送出すること。"""
        empty_df = pd.DataFrame({"予測価格": [], "取引価格（総額）": []})

        with pytest.raises(ValueError, match="空"):
            compute_metrics(empty_df)

    def test_compute_metrics_zero_actual_returns_nan_mape(self) -> None:
        """境界値: 実績価格が全て0の場合はMAPEがnanになること。"""
        merged = pd.DataFrame(
            {
                "予測価格": [100, 200],
                "取引価格（総額）": [0, 0],
            }
        )
        metrics = compute_metrics(merged)

        assert math.isnan(metrics["MAPE"])
        # MAE・RMSEは計算できること
        assert not math.isnan(metrics["MAE"])
        assert not math.isnan(metrics["RMSE"])
