"""東京都不動産取引価格予測 Streamlitアプリ。

UI構成と画面フロー制御のみを担当する。
ビジネスロジック（前処理・推論・グラフ描画）は predict.py / visualize.py / evaluate.py に委譲する。
"""

import logging
import math
from pathlib import Path

import pandas as pd
import streamlit as st

from evaluate import compute_metrics, load_ground_truth, merge_predictions
from predict import load_model, predict
from visualize import (
    plot_actual_vs_predicted,
    plot_price_boxplot_by_city,
    plot_price_by_city,
    plot_price_distribution,
    plot_residuals,
)

# ロギング設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# モデルファイルのパス（src/ から見た相対パス）
_MODEL_PATH = Path(__file__).parent.parent / "models" / "tokyo_realestate_model.pkl"


@st.cache_resource
def _load_model_cached() -> dict:
    """モデルをキャッシュ付きで読み込む。

    Returns
    -------
    dict
        モデルartifact
    """
    return load_model(_MODEL_PATH)


@st.cache_data
def _run_predict(df: pd.DataFrame, _artifact: dict) -> pd.DataFrame:
    """予測をキャッシュ付きで実行する。

    Parameters
    ----------
    df : pd.DataFrame
        入力DataFrame
    _artifact : dict
        モデルartifact（アンダースコアプレフィクスでハッシュ対象外）

    Returns
    -------
    pd.DataFrame
        予測結果（ID, 予測価格）
    """
    return predict(df, _artifact)


def _format_yen(value: float) -> str:
    """金額を「¥XX,XXX,XXX 円」形式にフォーマットする。

    Parameters
    ----------
    value : float
        フォーマットする金額

    Returns
    -------
    str
        フォーマット済みの文字列
    """
    return f"¥{int(value):,} 円"


# ---- アプリ本体 ----

st.title("東京都不動産取引価格予測")
st.warning(
    "本アプリの予測値は参考値であり、実際の取引価格を保証するものではありません。",
    icon="⚠️",
)

# 1. CSVアップロード
uploaded_file = st.file_uploader(
    "予測用CSVファイルをアップロードしてください（cp932エンコーディング）",
    type=["csv"],
)

if uploaded_file is None:
    st.info("CSVファイルをアップロードすると予測を実行します。")
    st.stop()

# 2. モデル読み込み
try:
    artifact = _load_model_cached()
except Exception as e:
    logger.exception("モデルの読み込みに失敗しました")
    st.error(f"モデルの読み込みに失敗しました。管理者に連絡してください。（詳細: {e}）")
    st.stop()

# 3. CSVの読み込みとバリデーション
try:
    input_df = pd.read_csv(uploaded_file, encoding="cp932")
except UnicodeDecodeError:
    st.error("CSVのエンコーディングが正しくありません。cp932（Shift_JIS）形式のファイルをアップロードしてください。")
    st.stop()
except Exception as e:
    logger.exception("CSVの読み込みに失敗しました")
    st.error(f"CSVの読み込みに失敗しました: {e}")
    st.stop()

# 4. 予測実行
with st.spinner("予測を実行しています..."):
    try:
        pred_df = _run_predict(input_df, artifact)
    except ValueError as e:
        st.error(f"入力データのバリデーションエラー: {e}")
        st.stop()
    except Exception as e:
        logger.exception("予測処理中にエラーが発生しました")
        st.error(f"予測処理中にエラーが発生しました。入力データを確認してください。（詳細: {e}）")
        st.stop()

st.success(f"予測が完了しました（{len(pred_df):,} 件）")

# 5. 統計サマリー表示（縦並び・st.columns不使用）
# NOTE: st.columns で横並びにすると列幅が狭く長い数値が切れるため、縦並びで表示する
st.subheader("予測結果サマリー")
prices = pred_df["予測価格"]
st.metric("予測件数", f"{len(pred_df):,} 件")
st.metric("平均予測価格", _format_yen(prices.mean()))
st.metric("中央値", _format_yen(prices.median()))
st.metric("最大値", _format_yen(prices.max()))
st.metric("最小値", _format_yen(prices.min()))

# 6. 市区町村名カラムを結合してグラフ表示用データを準備
# input_dfにある市区町村名をpred_dfにマージする
city_col = "市区町村名"
if city_col in input_df.columns:
    viz_df = pred_df.merge(input_df[["ID", city_col]], on="ID", how="left")
else:
    viz_df = pred_df.copy()

# 7. グラフ表示
st.subheader("予測価格の分布")
fig_hist = plot_price_distribution(pred_df)
st.plotly_chart(fig_hist, use_container_width=True)

if city_col in viz_df.columns:
    st.subheader("市区町村名別 予測価格集計")
    fig_bar = plot_price_by_city(viz_df)
    st.plotly_chart(fig_bar, use_container_width=True)

    st.subheader("市区町村名別 予測価格分布（箱ひげ図）")
    fig_box = plot_price_boxplot_by_city(viz_df)
    st.plotly_chart(fig_box, use_container_width=True)
else:
    st.info("入力CSVに「市区町村名」カラムがないため、市区町村別グラフは表示できません。")

# 8. ダウンロードボタン
# NOTE: 出力CSVは日本語がヘッダーのみで数値データが大半を占めるため、
# NumbersやExcelがcp932（Shift-JIS）をエンコーディング自動検出できない。
# utf-8-sig（UTF-8 with BOM）はBOMによりExcel・Numbers共にUTF-8と正しく認識される。
st.subheader("予測結果ダウンロード")
st.download_button(
    label="予測結果をダウンロード（CSV）",
    data=pred_df.to_csv(index=False).encode("utf-8-sig"),
    file_name="prediction_result.csv",
    mime="text/csv",
)

# 9. 検証モード（実績データとの比較）
st.divider()
st.subheader("検証モード（予測 vs 実績）")
st.caption(
    "正解データCSV（ID・取引価格（総額）カラムを含むcp932エンコーディング）を"
    "アップロードすると、誤差指標とグラフを表示します。"
)

truth_file = st.file_uploader(
    "正解データCSVをアップロードしてください",
    type=["csv"],
    key="truth_uploader",
)

if truth_file is not None:
    # 正解データの読み込み
    try:
        truth_df = load_ground_truth(truth_file, encoding="cp932")
    except UnicodeDecodeError:
        st.error(
            "正解データCSVのエンコーディングが正しくありません。"
            "cp932（Shift_JIS）形式のファイルをアップロードしてください。"
        )
        st.stop()
    except ValueError as e:
        st.error(f"正解データCSVのバリデーションエラー: {e}")
        st.stop()

    # 予測結果と正解データの結合
    try:
        merged_df = merge_predictions(pred_df, truth_df)
    except Exception as e:
        logger.exception("予測結果と正解データの結合に失敗しました")
        st.error(f"データの結合に失敗しました: {e}")
        st.stop()

    if merged_df.empty:
        st.warning("予測結果と正解データに共通するIDがありませんでした。IDの形式が一致しているか確認してください。")
        st.stop()

    # 誤差指標の算出
    try:
        metrics = compute_metrics(merged_df)
    except ValueError as e:
        st.error(f"誤差指標の計算に失敗しました: {e}")
        st.stop()

    st.success(f"検証データ: {len(merged_df):,} 件")

    # 誤差指標の表示
    st.subheader("誤差指標")
    st.metric("MAE（平均絶対誤差）", _format_yen(metrics["MAE"]))
    st.metric("RMSE（二乗平均平方根誤差）", _format_yen(metrics["RMSE"]))
    mape_val = metrics["MAPE"]
    st.metric(
        "MAPE（平均絶対パーセント誤差）",
        f"{mape_val:.2f} %" if not math.isnan(mape_val) else "N/A",
    )

    # 予測値 vs 実績値 散布図
    st.subheader("予測値 vs 実績値")
    fig_scatter = plot_actual_vs_predicted(merged_df)
    st.plotly_chart(fig_scatter, use_container_width=True)

    # 残差プロット
    st.subheader("残差プロット")
    fig_residuals = plot_residuals(merged_df)
    st.plotly_chart(fig_residuals, use_container_width=True)

    # 検証結果ダウンロード
    st.subheader("検証結果ダウンロード")
    st.download_button(
        label="検証結果をダウンロード（CSV）",
        data=merged_df.to_csv(index=False).encode("utf-8-sig"),
        file_name="evaluation_result.csv",
        mime="text/csv",
    )
