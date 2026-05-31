"""可視化モジュール。

Plotlyを用いたグラフ生成関数群を提供する。
全関数は pd.DataFrame を受け取り plotly.graph_objects.Figure を返す。
matplotlibは日本語フォント問題を避けるため使用しない。

グラフ関数一覧:
  予測価格関連: plot_price_distribution, plot_price_by_city, plot_price_boxplot_by_city
  検証（予測 vs 実績）: plot_actual_vs_predicted, plot_residuals
"""

import logging

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.graph_objects import Figure

logger = logging.getLogger(__name__)

# 金額フォーマット用ヘルパー
_PRICE_COL = "予測価格"
_CITY_COL = "市区町村名"
# 検証グラフ用カラム名
_ACTUAL_COL = "取引価格（総額）"


def _fmt_yen(value: float) -> str:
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


def plot_price_distribution(df: pd.DataFrame) -> Figure:
    """予測価格のヒストグラムを描画する。

    Parameters
    ----------
    df : pd.DataFrame
        「予測価格」カラムを含むDataFrame（predict()の出力）

    Returns
    -------
    Figure
        予測価格の分布ヒストグラム
    """
    fig = px.histogram(
        df,
        x=_PRICE_COL,
        nbins=50,
        title="予測価格の分布",
        labels={_PRICE_COL: "予測価格（円）"},
        color_discrete_sequence=["#636EFA"],
    )
    fig.update_layout(
        xaxis_title="予測価格（円）",
        yaxis_title="件数",
        bargap=0.05,
    )
    # x軸のticktextをカンマ区切り円表記にする
    fig.update_xaxes(tickformat=",")
    logger.debug("plot_price_distribution: %d 件のデータをプロット", len(df))
    return fig


def plot_price_by_city(df: pd.DataFrame) -> Figure:
    """市区町村名別の予測価格集計棒グラフ（平均・中央値・件数）を描画する。

    Parameters
    ----------
    df : pd.DataFrame
        「予測価格」と「市区町村名」カラムを含むDataFrame

    Returns
    -------
    Figure
        市区町村名別の平均・中央値の棒グラフ（件数はホバー情報に含む）
    """
    # 集計処理
    agg_df = df.groupby(_CITY_COL)[_PRICE_COL].agg(平均価格="mean", 中央値="median", 件数="count").reset_index()
    agg_df = agg_df.sort_values("平均価格", ascending=False)

    logger.debug(
        "plot_price_by_city: %d 市区町村を集計 (入力 %d 件)",
        len(agg_df),
        len(df),
    )

    fig = go.Figure()

    # 平均価格バー
    fig.add_trace(
        go.Bar(
            name="平均価格",
            x=agg_df[_CITY_COL],
            y=agg_df["平均価格"],
            customdata=agg_df[["件数", "中央値"]],
            hovertemplate=(
                "<b>%{x}</b><br>"
                "平均価格: ¥%{y:,.0f} 円<br>"
                "中央値: ¥%{customdata[1]:,.0f} 円<br>"
                "件数: %{customdata[0]} 件<extra></extra>"
            ),
            marker_color="#636EFA",
        )
    )

    # 中央値バー
    fig.add_trace(
        go.Bar(
            name="中央値",
            x=agg_df[_CITY_COL],
            y=agg_df["中央値"],
            customdata=agg_df[["件数"]],
            hovertemplate=("<b>%{x}</b><br>中央値: ¥%{y:,.0f} 円<br>件数: %{customdata[0]} 件<extra></extra>"),
            marker_color="#EF553B",
        )
    )

    fig.update_layout(
        title="市区町村名別 予測価格（平均・中央値）",
        xaxis_title="市区町村名",
        yaxis_title="予測価格（円）",
        barmode="group",
        xaxis_tickangle=-45,
        yaxis_tickformat=",",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    return fig


def plot_price_boxplot_by_city(df: pd.DataFrame) -> Figure:
    """市区町村名別の予測価格箱ひげ図を描画する。

    Parameters
    ----------
    df : pd.DataFrame
        「予測価格」と「市区町村名」カラムを含むDataFrame

    Returns
    -------
    Figure
        市区町村名別の箱ひげ図
    """
    # 中央値順にソートするための順序を決定
    order_df = df.groupby(_CITY_COL)[_PRICE_COL].median().sort_values(ascending=False).reset_index()
    city_order = order_df[_CITY_COL].tolist()

    logger.debug(
        "plot_price_boxplot_by_city: %d 市区町村をプロット (入力 %d 件)",
        len(city_order),
        len(df),
    )

    fig = px.box(
        df,
        x=_CITY_COL,
        y=_PRICE_COL,
        category_orders={_CITY_COL: city_order},
        title="市区町村名別 予測価格の分布（箱ひげ図）",
        labels={_CITY_COL: "市区町村名", _PRICE_COL: "予測価格（円）"},
        color_discrete_sequence=["#636EFA"],
    )
    fig.update_layout(
        xaxis_title="市区町村名",
        yaxis_title="予測価格（円）",
        xaxis_tickangle=-45,
        yaxis_tickformat=",",
    )
    return fig


def plot_actual_vs_predicted(df: pd.DataFrame) -> Figure:
    """予測値 vs 実績値の散布図を描画する。

    Parameters
    ----------
    df : pd.DataFrame
        「予測価格」と「取引価格（総額）」カラムを含むDataFrame

    Returns
    -------
    Figure
        散布図（理想ラインy=x付き）
    """
    fig = px.scatter(
        df,
        x=_ACTUAL_COL,
        y=_PRICE_COL,
        title="予測値 vs 実績値",
        labels={_ACTUAL_COL: "実績価格（円）", _PRICE_COL: "予測価格（円）"},
        opacity=0.6,
        color_discrete_sequence=["#636EFA"],
    )

    # y=x の対角線（理想の予測ライン）を追加
    if not df.empty:
        min_val = min(df[_ACTUAL_COL].min(), df[_PRICE_COL].min())
        max_val = max(df[_ACTUAL_COL].max(), df[_PRICE_COL].max())
    else:
        min_val, max_val = 0, 1
    fig.add_trace(
        go.Scatter(
            x=[min_val, max_val],
            y=[min_val, max_val],
            mode="lines",
            name="y = x（理想）",
            line=dict(color="red", dash="dash"),
        )
    )

    fig.update_layout(
        xaxis_title="実績価格（円）",
        yaxis_title="予測価格（円）",
        xaxis_tickformat=",",
        yaxis_tickformat=",",
    )
    logger.debug("plot_actual_vs_predicted: %d 件をプロット", len(df))
    return fig


def plot_residuals(df: pd.DataFrame) -> Figure:
    """残差プロット（予測価格 - 実績価格）を描画する。

    Parameters
    ----------
    df : pd.DataFrame
        「予測価格」と「取引価格（総額）」カラムを含むDataFrame

    Returns
    -------
    Figure
        残差プロット（y=0の基準線付き）
    """
    plot_df = df.copy()
    plot_df["残差"] = plot_df[_PRICE_COL] - plot_df[_ACTUAL_COL]

    fig = px.scatter(
        plot_df,
        x=_ACTUAL_COL,
        y="残差",
        title="残差プロット（予測価格 - 実績価格）",
        labels={_ACTUAL_COL: "実績価格（円）", "残差": "残差（円）"},
        opacity=0.6,
        color_discrete_sequence=["#636EFA"],
    )

    # y=0 の基準線を追加（残差ゼロが理想）
    fig.add_hline(y=0, line_dash="dash", line_color="red", annotation_text="残差 = 0")

    fig.update_layout(
        xaxis_title="実績価格（円）",
        yaxis_title="残差（円）",
        xaxis_tickformat=",",
        yaxis_tickformat=",",
    )
    logger.debug("plot_residuals: %d 件をプロット", len(df))
    return fig
