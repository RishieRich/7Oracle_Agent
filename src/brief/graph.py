"""Wiring only. Read this file to see the whole system.

collect -> rank -> review x5 (load -> write <-> check -> finish) -> edit <-> proof -> gate -> publish
                                                                                           or keep_previous
"""

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from brief.agents.check import agent as check
from brief.agents.edit import agent as edit
from brief.agents.rank import agent as rank
from brief.agents.write import agent as write
from brief.nodes import collect, gate, item, publish
from brief.state import Context, ItemOutput, ItemState, RunState


def build_review():
    """One must-read, with its own write/check loop."""
    graph = StateGraph(ItemState, context_schema=Context, output_schema=ItemOutput)
    graph.add_node("load", item.load)
    graph.add_node("write", write.node)
    graph.add_node("check", check.node)
    graph.add_node("finish", item.finish)
    graph.add_edge(START, "load")
    graph.add_edge("load", "write")
    graph.add_edge("write", "check")
    graph.add_conditional_edges("check", check.route, ["write", "finish"])
    graph.add_edge("finish", END)
    return graph.compile()


def fan_out(state: RunState):
    """One review per must-read, in parallel. Each gets only its own post."""
    posts = {c["id"]: c for c in state["candidates"]}
    return [Send("review", {"candidate": posts[p["id"]]}) for p in state["picks"]["must"]] or "edit"


def build(checkpointer=None):
    graph = StateGraph(RunState, context_schema=Context)
    graph.add_node("collect", collect.node)
    graph.add_node("rank", rank.node)
    graph.add_node("review", build_review())
    graph.add_node("edit", edit.node)
    graph.add_node("proof", edit.proof)
    graph.add_node("gate", gate.node)
    graph.add_node("publish", publish.publish)
    graph.add_node("keep_previous", publish.keep_previous)
    graph.add_edge(START, "collect")
    graph.add_edge("collect", "rank")
    graph.add_conditional_edges("rank", fan_out, ["review", "edit"])
    graph.add_edge("review", "edit")
    graph.add_edge("edit", "proof")
    graph.add_conditional_edges("proof", edit.route, ["edit", "gate"])
    graph.add_conditional_edges("gate", gate.route, ["publish", "keep_previous"])
    graph.add_edge("publish", END)
    graph.add_edge("keep_previous", END)
    return graph.compile(checkpointer=checkpointer)
