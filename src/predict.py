"""予測ロジックモジュール。

モデルの読み込み、入力データの前処理、推論、逆変換を担当する。
app.py からのみ呼び出される前提で設計されている。
"""

import logging
import pickle
from pathlib import Path

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

# 必須カラム（IDを含む）
_REQUIRED_EXTRA_COLS: list[str] = ["ID"]


def load_model(model_path: Path) -> dict:
    """学習済みモデルartifactをpklファイルから読み込む。

    Parameters
    ----------
    model_path : Path
        モデルファイルのパス（models/tokyo_realestate_model.pkl）

    Returns
    -------
    dict
        model, label_encoders, cat_features, num_features,
        all_features, encoded_cat_features を含むdict

    Notes
    -----
    この関数は app.py 側で @st.cache_resource デコレータを付けて呼び出すこと。
    内部リソース（models/配下）のみを対象とし、ユーザーアップロードファイルには使用しない。
    """
    logger.info("モデルを読み込みます: %s", model_path)
    with model_path.open("rb") as f:
        artifact = pickle.load(f)  # noqa: S301 - 内部固定パスのみ使用
    logger.info("モデルの読み込みが完了しました")
    return artifact


def preprocess(df: pd.DataFrame, artifact: dict) -> pd.DataFrame:
    """入力DataFrameを前処理して特徴量行列を返す。

    Parameters
    ----------
    df : pd.DataFrame
        入力CSV（cp932）から読み込んだDataFrame
    artifact : dict
        load_model() で読み込んだモデルartifact

    Returns
    -------
    pd.DataFrame
        モデル入力用の特徴量行列（all_features の順序に揃えたもの）

    Raises
    ------
    ValueError
        必須カラムが不足している場合。不足カラム名をメッセージに含む。
    """
    cat_features: list[str] = artifact["cat_features"]
    num_features: list[str] = artifact["num_features"]
    label_encoders: dict = artifact["label_encoders"]
    all_features: list[str] = artifact["all_features"]

    # 必須カラムの存在チェック
    required_cols = _REQUIRED_EXTRA_COLS + cat_features + num_features
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        raise ValueError(f"入力CSVに必須カラムが不足しています: {missing_cols}")

    result = df.copy()

    # --- カテゴリ変数の前処理 ---
    # 欠損値を '不明' で補完 → LabelEncoderでエンコード
    # 未知ラベルは '不明' にフォールバックする
    for col in cat_features:
        # 前処理前の欠損件数をログに記録
        missing_before = result[col].isna().sum()
        result[col] = result[col].fillna("不明").astype(str)

        encoder = label_encoders[col]
        known_labels = set(encoder.classes_)

        # 未知ラベルのフォールバック先を決定する
        # '不明' が classes_ に含まれる場合はそれを使用し、含まれない場合は
        # 最初のクラス（アルファベット順先頭）を使用する
        if "不明" in known_labels:
            fallback_label = "不明"
        else:
            fallback_label = encoder.classes_[0]
            logger.warning(
                "列 '%s' のLabelEncoderに '不明' クラスがありません。フォールバック先を '%s' に設定します。",
                col,
                fallback_label,
            )

        # 未知ラベルをフォールバック先に置き換える
        unknown_mask = ~result[col].isin(known_labels)
        unknown_count = unknown_mask.sum()
        if unknown_count > 0:
            logger.warning(
                "列 '%s' に未知ラベルが %d 件あります。'%s' にフォールバックします。",
                col,
                unknown_count,
                fallback_label,
            )
        result[col] = result[col].where(~unknown_mask, other=fallback_label)

        # LabelEncoderでエンコード
        encoded_col = f"{col}_encoded"
        result[encoded_col] = encoder.transform(result[col])

        logger.debug(
            "列 '%s': 欠損補完 %d 件, 未知ラベル置換 %d 件",
            col,
            missing_before,
            unknown_count,
        )

    # --- 数値変数の前処理 ---
    # NOTE: pd.to_numeric(errors='coerce') で変換不可能な値はNaNになる
    for col in num_features:
        missing_before = result[col].isna().sum()
        result[col] = pd.to_numeric(result[col], errors="coerce")
        missing_after = result[col].isna().sum()
        diff = missing_after - missing_before
        if diff > 0:
            logger.warning(
                "列 '%s': 数値変換で %d 件が NaN になりました。",
                col,
                diff,
            )

    # --- 特徴量の順序をall_featuresに揃える ---
    return result[all_features]


def predict(df: pd.DataFrame, artifact: dict) -> pd.DataFrame:
    """前処理 → 推論 → 逆変換の一連処理を実行する。

    Parameters
    ----------
    df : pd.DataFrame
        入力CSV（cp932）から読み込んだDataFrame
    artifact : dict
        load_model() で読み込んだモデルartifact

    Returns
    -------
    pd.DataFrame
        2カラム（ID, 予測価格）のDataFrame。予測価格は円単位のint型。

    Raises
    ------
    ValueError
        必須カラムが不足している場合（preprocess内で送出）。
    """
    # 入力が空の場合はLightGBMがエラーを送出するため、早期リターンする
    if df.empty:
        logger.info("入力DataFrameが空のため、空の結果を返します")
        return pd.DataFrame({"ID": pd.Series(dtype=str), "予測価格": pd.Series(dtype=int)})

    model = artifact["model"]

    # IDを保持しておく（前処理後のDataFrameには含まれない）
    ids = df["ID"].copy()
    logger.info("予測を開始します: %d 件", len(df))

    # 前処理
    X = preprocess(df, artifact)

    # 推論（log1p空間で予測）
    log_pred = model.predict(X)

    # 逆変換: expm1 で円単位に戻し int にキャスト
    pred_price = np.expm1(log_pred).astype(int)

    result_df = pd.DataFrame({"ID": ids, "予測価格": pred_price})
    logger.info("予測が完了しました: %d 件", len(result_df))
    return result_df
