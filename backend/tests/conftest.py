import pytest
from backend.main import rate_limiter


@pytest.fixture(autouse=True)
def _reset_rate_limiter():
    """Reset in-memory rate-limit counters between tests so production code needs no test bypass."""
    rate_limiter.reset()
    yield
    rate_limiter.reset()
