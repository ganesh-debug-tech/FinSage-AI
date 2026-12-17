"""Dependency-free statistical helpers powering FinSage insights.

These functions are deliberately small and deterministic so forecasts and
anomaly scores can be tested and explained without pulling in NumPy,
pandas or scikit-learn.
"""

from statistics import mean, pstdev


def linear_forecast(values: list[float], periods_ahead: int = 1) -> float:
    """Least-squares linear projection of the next value in a series."""
    count = len(values)
    if count == 0:
        return 0.0
    if count == 1:
        return max(values[0], 0.0)

    xs = list(range(count))
    mean_x = mean(xs)
    mean_y = mean(values)
    denominator = sum((x - mean_x) ** 2 for x in xs)
    slope = (
        sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, values)) / denominator
        if denominator
        else 0.0
    )
    intercept = mean_y - slope * mean_x
    projected = intercept + slope * (count - 1 + periods_ahead)
    return max(projected, 0.0)


def moving_average_forecast(values: list[float], window: int = 3) -> float:
    """Average of the most recent ``window`` observations."""
    if not values:
        return 0.0
    recent = values[-window:] if window > 0 else values
    return max(sum(recent) / len(recent), 0.0)


def blended_forecast(values: list[float]) -> float:
    """Blend the linear trend with a moving average for a smoother estimate."""
    if len(values) < 2:
        return moving_average_forecast(values)
    trend = linear_forecast(values)
    average = moving_average_forecast(values)
    return max(0.6 * trend + 0.4 * average, 0.0)


def z_score(value: float, values: list[float]) -> float:
    """Standard score of ``value`` within ``values`` (0 when std is 0)."""
    if len(values) < 2:
        return 0.0
    std = pstdev(values)
    if std == 0:
        return 0.0
    return (value - mean(values)) / std


def coefficient_of_variation(values: list[float]) -> float:
    """Relative volatility (std / mean); 0 when the mean is non-positive."""
    if not values:
        return 0.0
    average = mean(values)
    if average <= 0:
        return 0.0
    return pstdev(values) / average
