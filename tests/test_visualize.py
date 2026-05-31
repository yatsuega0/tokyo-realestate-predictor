"""visualize.py の単体テスト。

テスト対象:
- plot_price_distribution: 予測価格ヒストグラム
- plot_price_by_city: 市区町村名別集計棒グラフ
- plot_price_boxplot_by_city: 市区町村名別箱ひげ図
- plot_actual_vs_predicted: 予測値 vs 実績値 散布図
- plot_residuals: 残差プロット

全関数が plotly.graph_objects.Figure を返すこと、および
空DataFrame・単一カテゴリのエッジケースでエラーにならないことを確認する。
"""

import pandas as pd
import pytest
from plotly.graph_objects import Figure

from visualize import (
    plot_actual_vs_predicted,
    plot_price_boxplot_by_city,
    plot_price_by_city,
    plot_price_distribution,
    plot_residuals,
)


@pytest.fixture
def price_df() -> pd.DataFrame:
    """予測価格と市区町村名を含むテスト用 DataFrame（複数市区町村）を返す。"""
    return pd.DataFrame(
        {
            "予測価格": [30_000_000, 50_000_000, 40_000_000, 45_000_000, 35_000_000],
            "市区町村名": ["世田谷区", "渋谷区", "世田谷区", "渋谷区", "新宿区"],
        }
    )


@pytest.fixture
def single_city_df() -> pd.DataFrame:
    """市区町村名が 1 種類のみの DataFrame を返す。"""
    return pd.DataFrame(
        {
            "予測価格": [30_000_000, 50_000_000, 40_000_000],
            "市区町村名": ["世田谷区", "世田谷区", "世田谷区"],
        }
    )


class TestPlotPriceDistribution:
    def test_plot_price_distribution_returns_figure(self, price_df: pd.DataFrame) -> None:
        """正常系: Figure オブジェクトを返すこと。"""
        fig = plot_price_distribution(price_df)
        assert isinstance(fig, Figure)

    def test_plot_price_distribution_empty_df(self) -> None:
        """境界値: 空 DataFrame でもエラーにならず Figure を返すこと。"""
        empty_df = pd.DataFrame({"予測価格": []})
        fig = plot_price_distribution(empty_df)
        assert isinstance(fig, Figure)


class TestPlotPriceByCity:
    def test_plot_price_by_city_returns_figure(self, price_df: pd.DataFrame) -> None:
        """正常系: Figure オブジェクトを返すこと。"""
        fig = plot_price_by_city(price_df)
        assert isinstance(fig, Figure)

    def test_plot_price_by_city_single_city(self, single_city_df: pd.DataFrame) -> None:
        """境界値: 市区町村名が 1 種類のみでもグラフが生成されること。"""
        fig = plot_price_by_city(single_city_df)
        assert isinstance(fig, Figure)

    def test_plot_price_by_city_empty_df(self) -> None:
        """境界値: 空 DataFrame でもエラーにならず Figure を返すこと。"""
        empty_df = pd.DataFrame({"予測価格": [], "市区町村名": []})
        fig = plot_price_by_city(empty_df)
        assert isinstance(fig, Figure)


class TestPlotPriceBoxplotByCity:
    def test_plot_price_boxplot_by_city_returns_figure(self, price_df: pd.DataFrame) -> None:
        """正常系: Figure オブジェクトを返すこと。"""
        fig = plot_price_boxplot_by_city(price_df)
        assert isinstance(fig, Figure)

    def test_plot_price_boxplot_by_city_single_city(self, single_city_df: pd.DataFrame) -> None:
        """境界値: 市区町村名が 1 種類のみでもグラフが生成されること。"""
        fig = plot_price_boxplot_by_city(single_city_df)
        assert isinstance(fig, Figure)

    def test_plot_price_boxplot_by_city_empty_df(self) -> None:
        """境界値: 空 DataFrame でもエラーにならず Figure を返すこと。"""
        empty_df = pd.DataFrame({"予測価格": [], "市区町村名": []})
        fig = plot_price_boxplot_by_city(empty_df)
        assert isinstance(fig, Figure)


@pytest.fixture
def eval_df() -> pd.DataFrame:
    """予測価格と取引価格（総額）を含むテスト用DataFrame。"""
    return pd.DataFrame(
        {
            "予測価格": [30_000_000, 50_000_000, 40_000_000],
            "取引価格（総額）": [28_000_000, 55_000_000, 42_000_000],
        }
    )


class TestPlotActualVsPredicted:
    def test_plot_actual_vs_predicted_returns_figure(self, eval_df: pd.DataFrame) -> None:
        """正常系: Figure オブジェクトを返すこと。"""
        fig = plot_actual_vs_predicted(eval_df)
        assert isinstance(fig, Figure)

    def test_plot_actual_vs_predicted_empty_df(self) -> None:
        """境界値: 空 DataFrame でもエラーにならず Figure を返すこと。"""
        empty_df = pd.DataFrame({"予測価格": [], "取引価格（総額）": []})
        fig = plot_actual_vs_predicted(empty_df)
        assert isinstance(fig, Figure)


class TestPlotResiduals:
    def test_plot_residuals_returns_figure(self, eval_df: pd.DataFrame) -> None:
        """正常系: Figure オブジェクトを返すこと。"""
        fig = plot_residuals(eval_df)
        assert isinstance(fig, Figure)

    def test_plot_residuals_empty_df(self) -> None:
        """境界値: 空 DataFrame でもエラーにならず Figure を返すこと。"""
        empty_df = pd.DataFrame({"予測価格": [], "取引価格（総額）": []})
        fig = plot_residuals(empty_df)
        assert isinstance(fig, Figure)
