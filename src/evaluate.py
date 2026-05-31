"""予測結果の検証モジュール。

正解データ（実績価格）と予測結果を結合し、誤差指標（MAE/RMSE/MAPE）を算出する。
app.py からのみ呼び出される前提で設計されている。
"""

import logging
import math
from pathlib import Path
from typing import IO

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

# カラム名定数（変更時はこのファイル内の定数を修正する）
_ID_COL: str = "ID"
_PRED_COL: str = "予測価格"
_TRUTH_COL: str = "取引価格（総額）"


def load_ground_truth(path: Path | IO[bytes], encoding: str = "cp932") -> pd.DataFrame:
    """正解データCSVを読み込む。

    Parameters
    ----------
    path : Path | IO[bytes]
        CSVファイルのパス、またはファイルオブジェクト（st.file_uploader 互換）
    encoding : str, optional
        CSVのエンコーディング, by default "cp932"

    Returns
    -------
    pd.DataFrame
        ID と 取引価格（総額）の2カラムを持つDataFrame

    Raises
    ------
    ValueError
        必須カラム（ID, 取引価格（総額））が不足している場合
    """
    logger.info("正解データを読み込みます")
    df = pd.read_csv(path, encoding=encoding)

    # 必須カラムの存在チェック
    required_cols = [_ID_COL, _TRUTH_COL]
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        raise ValueError(
            f"正解データCSVに必須カラムが不足しています: {missing_cols}\n"
            f"アップロードされたCSVの実際のカラム名: {df.columns.tolist()}"
        )

    logger.info("正解データを読み込みました: %d 件", len(df))
    return df[[_ID_COL, _TRUTH_COL]]


def merge_predictions(pred_df: pd.DataFrame, truth_df: pd.DataFrame) -> pd.DataFrame:
    """予測結果と正解データをIDで結合する。

    Parameters
    ----------
    pred_df : pd.DataFrame
        predict() が返す予測結果（ID, 予測価格）
    truth_df : pd.DataFrame
        load_ground_truth() が返す正解データ（ID, 取引価格（総額））

    Returns
    -------
    pd.DataFrame
        ID, 予測価格, 取引価格（総額）の3カラムを持つDataFrame（内部結合）

    Notes
    -----
    - 結合キー（ID）は結合前に文字列型に統一してから結合を行う（型不一致による結合漏れを防止）
    - この結合は1対1を前提とする
    """
    rows_pred = len(pred_df)
    rows_truth = len(truth_df)
    logger.info("結合前: 予測 %d 件, 正解 %d 件", rows_pred, rows_truth)

    # 結合キーのデータ型を文字列型に統一する
    pred_df = pred_df.copy()
    truth_df = truth_df.copy()
    pred_df[_ID_COL] = pred_df[_ID_COL].astype(str)
    truth_df[_ID_COL] = truth_df[_ID_COL].astype(str)

    # IDの一意性を確認する（重複があれば警告ログを出力）
    if pred_df[_ID_COL].duplicated().any():
        logger.warning("予測結果にIDの重複があります")
    if truth_df[_ID_COL].duplicated().any():
        logger.warning("正解データにIDの重複があります")

    # この結合は1対1を前提としている
    merged_df = pred_df.merge(truth_df, on=_ID_COL, how="inner")
    rows_merged = len(merged_df)
    logger.info(
        "結合後: %d 件（予測 %d 件のうち %d 件が正解データと一致）",
        rows_merged,
        rows_pred,
        rows_merged,
    )
    return merged_df


def compute_metrics(merged_df: pd.DataFrame) -> dict[str, float]:
    """予測値と実績値から誤差指標を算出する。

    Parameters
    ----------
    merged_df : pd.DataFrame
        merge_predictions() が返す結合済みDataFrame（予測価格, 取引価格（総額））

    Returns
    -------
    dict[str, float]
        MAE, RMSE, MAPE の辞書。キー: "MAE", "RMSE", "MAPE"
        MAPE は %単位。実績価格が全て0の場合はMAPE=nan。

    Raises
    ------
    ValueError
        merged_df が空の場合
    """
    if merged_df.empty:
        raise ValueError("結合済みDataFrameが空のため、誤差指標を計算できません")

    y_pred = merged_df[_PRED_COL].to_numpy(dtype=float)
    y_true = merged_df[_TRUTH_COL].to_numpy(dtype=float)
    errors = y_pred - y_true

    mae = float(np.mean(np.abs(errors)))
    rmse = float(math.sqrt(float(np.mean(errors**2))))

    # MAPE: 実績価格が0の行は計算対象外とする（ゼロ除算を回避）
    nonzero_mask = y_true != 0
    if nonzero_mask.sum() == 0:
        mape = float("nan")
        logger.warning("実績価格が全て0のためMAPEを計算できません")
    else:
        mape = float(np.mean(np.abs(errors[nonzero_mask] / y_true[nonzero_mask])) * 100)

    logger.info(
        "誤差指標を算出しました: MAE=%.0f, RMSE=%.0f, MAPE=%.2f%%",
        mae,
        rmse,
        mape,
    )
    return {"MAE": mae, "RMSE": rmse, "MAPE": mape}
