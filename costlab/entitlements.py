"""Chapter 20: buying people-scale AI. Per-seat plans, an allowance-plus-overage plan, a pooled credit plan, seat
reclamation, and a mixed assignment found by scanning. Usage is SIMULATED (seeded lognormal with an inactive share);
every price is INVENTED for the illustration and is no vendor's list price."""
import math
import random


def usage(n: int = 400, inactive: float = 0.18, mu: float = 5.0, sigma: float = 1.1, seed: int = 20) -> list:
    rng = random.Random(seed)
    return sorted((0 if rng.random() < inactive else int(math.exp(rng.gauss(mu, sigma)))) for _ in range(n))[::-1]


def flat_seats(u: list, price: float = 39.0, reclaim: bool = False) -> float:
    return price * sum(1 for x in u if (x > 0 or not reclaim))


def allowance_seats(u: list, price: float = 19.0, included: int = 300, overage: float = 0.04, reclaim: bool = False) -> float:
    return sum(price + max(x - included, 0) * overage for x in u if (x > 0 or not reclaim))


def pooled(u: list, per_request: float = 0.04, user_fee: float = 4.0, commit: float | None = None, reclaim: bool = False) -> float:
    """A pool of credits shared by everyone; a monthly commitment, if set, is paid whether used or not."""
    users = sum(1 for x in u if (x > 0 or not reclaim))
    used = sum(u) * per_request
    return users * user_fee + (max(used, commit) if commit is not None else used)


def mixed(u: list, k: int, seat_price: float = 39.0, per_request: float = 0.04, user_fee: float = 4.0) -> float:
    """The k heaviest users on flat seats, everyone else active on the pool; inactive users get nothing."""
    heavy, rest = u[:k], [x for x in u[k:] if x > 0]
    return k * seat_price + len(rest) * user_fee + sum(rest) * per_request


def best_mix(u: list, **kw) -> tuple:
    costs = [(mixed(u, k, **kw), k) for k in range(0, sum(1 for x in u if x > 0) + 1)]
    c, k = min(costs)
    return k, c


def breakeven_requests(seat_price: float = 39.0, per_request: float = 0.04, user_fee: float = 4.0) -> float:
    return (seat_price - user_fee) / per_request
