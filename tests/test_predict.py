"""predict.py の単体テスト。

テスト対象:
- load_model: モデルファイルの読み込みと必須キーの存在確認
- preprocess: 正常系・必須カラム不足・未知ラベル・欠損値の前処理
- predict: 出力カラム・件数・型・値域の確認
"""

import pandas as pd
import pytest

from predict import load_model, predict, preprocess


class TestLoadModel:
    def test_load_model_returns_required_keys(self, artifact: dict) -> None:
        """正常系: load_model が必要なキーをすべて含む dict を返すこと。"""
        required_keys = {
            "model",
            "label_encoders",
            "cat_features",
            "num_features",
            "all_features",
            "encoded_cat_features",
        }
        assert required_keys.issubset(set(artifact.keys()))


class TestPreprocess:
    def test_preprocess_normal_returns_correct_columns(
        self, sample_df: pd.DataFrame, artifact: dict
    ) -> None:
        """正常系: 前処理後の DataFrame が all_features のカラムを持つこと。"""
        result = preprocess(sample_df, artifact)
        assert list(result.columns) == artifact["all_features"]

    def test_preprocess_normal_row_count(
        self, sample_df: pd.DataFrame, artifact: dict
    ) -> None:
        """正常系: 前処理後の行数が入力と一致すること。"""
        result = preprocess(sample_df, artifact)
        assert len(result) == len(sample_df)

    def test_preprocess_missing_id_raises_value_error(
        self, sample_df: pd.DataFrame, artifact: dict
    ) -> None:
        """異常系: 'ID' カラムが不足している場合に ValueError が送出されること。"""
        df_missing = sample_df.drop(columns=["ID"])
        with pytest.raises(ValueError, match="ID"):
            preprocess(df_missing, artifact)

    def test_preprocess_missing_cat_column_raises_value_error(
        self, sample_df: pd.DataFrame, artifact: dict
    ) -> None:
        """異常系: カテゴリカラムが不足している場合に ValueError が送出されること。"""
        cat_col = artifact["cat_features"][0]
        df_missing = sample_df.drop(columns=[cat_col])
        with pytest.raises(ValueError, match=cat_col):
            preprocess(df_missing, artifact)

    def test_preprocess_missing_num_column_raises_value_error(
        self, sample_df: pd.DataFrame, artifact: dict
    ) -> None:
        """異常系: 数値カラムが不足している場合に ValueError が送出されること。"""
        num_col = artifact["num_features"][0]
        df_missing = sample_df.drop(columns=[num_col])
        with pytest.raises(ValueError, match=num_col):
            preprocess(df_missing, artifact)

    def test_preprocess_unknown_labels_no_error(
        self, sample_df: pd.DataFrame, artifact: dict
    ) -> None:
        """境界値: 全カテゴリ値が未知ラベルでもエラーにならないこと。"""
        df_unknown = sample_df.copy()
        for col in artifact["cat_features"]:
            df_unknown[col] = "UNKNOWN_LABEL_9999"
        result = preprocess(df_unknown, artifact)
        assert list(result.columns) == artifact["all_features"]

    def test_preprocess_nan_cat_values_no_error(
        self, sample_df: pd.DataFrame, artifact: dict
    ) -> None:
        """境界値: カテゴリカラムの欠損値（NaN）があってもエラーにならないこと。"""
        df_nan = sample_df.copy()
        for col in artifact["cat_features"]:
            df_nan[col] = None
        result = preprocess(df_nan, artifact)
        assert list(result.columns) == artifact["all_features"]

    def test_preprocess_numeric_nan_no_error(
        self, sample_df: pd.DataFrame, artifact: dict
    ) -> None:
        """境界値: 数値カラムが全て NaN でもエラーにならないこと。"""
        df_nan = sample_df.copy()
        for col in artifact["num_features"]:
            df_nan[col] = float("nan")
        result = preprocess(df_nan, artifact)
        assert list(result.columns) == artifact["all_features"]


class TestPredict:
    def test_predict_output_columns(
        self, sample_df: pd.DataFrame, artifact: dict
    ) -> None:
        """正常系: 出力 DataFrame が 'ID' と '予測価格' の 2 カラムを持つこと。"""
        result = predict(sample_df, artifact)
        assert list(result.columns) == ["ID", "予測価格"]

    def test_predict_row_count(
        self, sample_df: pd.DataFrame, artifact: dict
    ) -> None:
        """正常系: 出力行数が入力行数と一致すること。"""
        result = predict(sample_df, artifact)
        assert len(result) == len(sample_df)

    def test_predict_price_is_int(
        self, sample_df: pd.DataFrame, artifact: dict
    ) -> None:
        """正常系: 予測価格が int 型（円単位）であること。"""
        result = predict(sample_df, artifact)
        assert result["予測価格"].dtype == int

    def test_predict_price_positive(
        self, sample_df: pd.DataFrame, artifact: dict
    ) -> None:
        """正常系: 全行の予測価格が正の値であること。"""
        result = predict(sample_df, artifact)
        assert (result["予測価格"] > 0).all()

    def test_predict_id_preserved(
        self, sample_df: pd.DataFrame, artifact: dict
    ) -> None:
        """正常系: 出力の ID が入力の ID と一致すること。"""
        result = predict(sample_df, artifact)
        assert list(result["ID"]) == list(sample_df["ID"])

    def test_predict_empty_df_returns_empty(self, artifact: dict) -> None:
        """境界値: 空 DataFrame を渡した場合に空の結果（0行）が返ること。"""
        # 必要カラムを含むが行数が 0 の DataFrame
        cols = ["ID"] + artifact["cat_features"] + artifact["num_features"]
        empty_df = pd.DataFrame(columns=cols)
        result = predict(empty_df, artifact)
        assert len(result) == 0
        assert list(result.columns) == ["ID", "予測価格"]
