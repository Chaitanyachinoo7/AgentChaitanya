from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

NodeFn = Callable[[dict], dict]


@dataclass(frozen=True)
class Node:
    name: str
    fn: NodeFn
    deps: tuple[str, ...] = field(default_factory=tuple)


def run_graph(nodes: list[Node], initial_data: dict) -> dict:
    data: dict = dict(initial_data)
    executed: set[str] = set()
    by_name = {n.name: n for n in nodes}
    remaining = set(by_name.keys())

    while remaining:
        progress = False
        for node_name in list(remaining):
            node = by_name[node_name]
            if all(dep in executed for dep in node.deps):
                out = node.fn(dict(data))
                if out:
                    data.update(out)
                executed.add(node.name)
                remaining.remove(node.name)
                progress = True
        if not progress:
            raise RuntimeError(f"workflow cycle or missing deps: {sorted(remaining)}")

    return data


_REGISTRY: dict[str, list[Node]] = {}


def register_workflow(name: str, nodes: list[Node]) -> None:
    _REGISTRY[name] = nodes


def run_workflow(workflow_name: str, initial_data: dict) -> dict:
    # Lazy-load built-in workflows
    if not _REGISTRY:
        from app.workflows.content import daily_report, health_check  # noqa: F401

    if workflow_name not in _REGISTRY:
        raise ValueError(f"unknown workflow: {workflow_name}")

    return run_graph(_REGISTRY[workflow_name], initial_data)
