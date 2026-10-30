"""Supplier-network propagation heuristic — NOT a graph neural network (FR-012, ADR-007).

network_score(s) = max over upstream u within 2 hops of decay^(hops-1) · Π edge weights · own(u)
"""

from __future__ import annotations

from dataclasses import dataclass

DECAY = 0.6
MAX_HOPS = 2
METHOD = "graph propagation heuristic (not a GNN)"


@dataclass(frozen=True)
class PropagationPath:
    upstream_id: str
    hops: int
    weight: float
    contribution: float


def upstream_paths(
    supplier_id: str,
    upstream: dict[str, list[tuple[str, float]]],
    own: dict[str, float],
    decay: float = DECAY,
    max_hops: int = MAX_HOPS,
) -> list[PropagationPath]:
    """Best (highest-contribution) simple path to each upstream supplier within ``max_hops``."""
    best: dict[str, PropagationPath] = {}
    frontier: list[tuple[str, int, float, frozenset[str]]] = [
        (supplier_id, 0, 1.0, frozenset({supplier_id}))
    ]
    while frontier:
        node, hops, weight, seen = frontier.pop(0)
        if hops == max_hops:
            continue
        for src, w in sorted(upstream.get(node, [])):
            if src in seen:
                continue
            path_w = weight * w
            contribution = decay**hops * path_w * own.get(src, 0.0)
            candidate = PropagationPath(src, hops + 1, round(path_w, 4), round(contribution, 4))
            current = best.get(src)
            if current is None or (candidate.contribution, -candidate.hops) > (
                current.contribution,
                -current.hops,
            ):
                best[src] = candidate
            frontier.append((src, hops + 1, path_w, seen | {src}))
    return sorted(best.values(), key=lambda p: (-p.contribution, p.hops, p.upstream_id))


def network_score(
    supplier_id: str, upstream: dict[str, list[tuple[str, float]]], own: dict[str, float]
) -> tuple[float, list[PropagationPath]]:
    paths = upstream_paths(supplier_id, upstream, own)
    return (max((p.contribution for p in paths), default=0.0), paths)
