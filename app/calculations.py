def _validate_prices(prices):
    if not prices:
        raise ValueError("prices must not be empty")

    for price in prices:
        if isinstance(price, bool) or not isinstance(price, (int, float)) or price <= 0:
            raise ValueError("prices must contain positive numbers")


def calculate_return(prices):
    _validate_prices(prices)
    return (prices[-1] - prices[0]) / prices[0] * 100


def moving_average(prices, period):
    _validate_prices(prices)
    if period > len(prices):
        raise ValueError("period must not exceed the number of prices")

    return [
        sum(prices[index : index + period]) / period
        for index in range(len(prices) - period + 1)
    ]
