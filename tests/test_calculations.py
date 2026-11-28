import pytest

from app.calculations import calculate_return, moving_average


def test_calculate_return_returns_ten_percent_for_price_increase():
    assert calculate_return([100, 110]) == 10.0


def test_calculate_return_returns_negative_ten_percent_for_price_decrease():
    assert calculate_return([100, 90]) == -10.0


def test_moving_average_returns_three_day_averages():
    assert moving_average([10, 20, 30, 40], 3) == [20, 30]


@pytest.mark.parametrize(
    "prices",
    [
        [],
        [100, None],
        [100, "110"],
        [100, 0],
        [100, -10],
    ],
)
def test_invalid_closing_prices_raise_value_error(prices):
    with pytest.raises(ValueError):
        calculate_return(prices)


def test_moving_average_period_longer_than_data_raises_value_error():
    with pytest.raises(ValueError):
        moving_average([10, 20], 3)


@pytest.mark.parametrize("period", [0, -1, 1.5])
def test_invalid_moving_average_period_raises_value_error(period):
    with pytest.raises(ValueError):
        moving_average([10, 20], period)
