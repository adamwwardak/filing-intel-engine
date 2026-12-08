"""Compare the centroids of two reporting periods when coverage supports it."""

from math import dist


def drift_distance(
    previous: tuple[float, ...],
    current: tuple[float, ...],
    *,
    previous_count: int,
    current_count: int,
) -> float | None:
    """Return the centroid distance when it clears the coverage-adjusted cutoff."""
    coverage = min(previous_count, current_count)
    if coverage < 2:
        return None

    cutoff = 0.25 if coverage >= 5 else 0.45
    distance = dist(previous, current)
    return distance if distance >= cutoff else None
