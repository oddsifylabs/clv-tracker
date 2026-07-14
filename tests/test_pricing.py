"""Unit tests for pricing math — the heart of the app."""
import math
import pytest
from app.pricing import (
    american_to_decimal,
    decimal_to_american,
    calc_clv_pct,
    calc_pnl,
    roi_pct,
    hit_rate,
)


class TestAmericanToDecimal:
    def test_plus_150(self):
        assert american_to_decimal(150) == 2.50

    def test_minus_110(self):
        assert math.isclose(american_to_decimal(-110), 1.9091, abs_tol=1e-4)

    def test_plus_100(self):
        assert american_to_decimal(100) == 2.0

    def test_minus_200(self):
        assert math.isclose(american_to_decimal(-200), 1.5, abs_tol=1e-4)

    def test_string_input(self):
        assert american_to_decimal("+150") == 2.50

    def test_zero_raises(self):
        with pytest.raises(ValueError):
            american_to_decimal(0)


class TestDecimalToAmerican:
    def test_2_50(self):
        assert decimal_to_american(2.50) == 150

    def test_1_91(self):
        assert decimal_to_american(1.9091) == -110

    def test_1_50(self):
        assert decimal_to_american(1.5) == -200

    def test_below_1_raises(self):
        with pytest.raises(ValueError):
            decimal_to_american(0.99)

    def test_roundtrip(self):
        for am in [-200, -150, -110, 100, 150, 200, 350, -300]:
            assert decimal_to_american(american_to_decimal(am)) == am


class TestCLV:
    def test_positive_clv(self):
        # You got +150 (2.50), closed at +130 (2.30). You beat the close.
        clv = calc_clv_pct(2.50, 2.30)
        assert math.isclose(clv, 8.70, abs_tol=0.01)

    def test_negative_clv(self):
        clv = calc_clv_pct(2.00, 2.20)
        assert math.isclose(clv, -9.09, abs_tol=0.01)

    def test_zero_clv(self):
        clv = calc_clv_pct(1.91, 1.91)
        assert clv == 0.0

    def test_invalid_closing_raises(self):
        with pytest.raises(ValueError):
            calc_clv_pct(1.91, 1.0)


class TestPNL:
    def test_win_profit(self):
        # $100 at +150 (2.50) -> win = $100 * (2.50 - 1) = $150
        assert calc_pnl("win", 100, 2.50) == 150.00

    def test_loss(self):
        assert calc_pnl("loss", 100, 1.91) == -100.00

    def test_push(self):
        assert calc_pnl("push", 100, 1.91) == 0.00

    def test_unknown_raises(self):
        with pytest.raises(ValueError):
            calc_pnl("void", 100, 1.91)


class TestAggregates:
    def test_roi_positive(self):
        # 1,000 risked, 50 profit = 5%
        assert roi_pct(50, 1000) == 5.0

    def test_roi_negative(self):
        assert roi_pct(-200, 1000) == -20.0

    def test_roi_zero_risked(self):
        assert roi_pct(0, 0) == 0.0

    def test_hit_rate(self):
        assert hit_rate(7, 10) == 70.0
        assert hit_rate(0, 0) == 0.0
