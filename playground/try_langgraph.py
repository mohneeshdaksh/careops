from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from pathways.ivf.models import LabResult
from pathways.ivf.red_flags import check_red_flags


class TriageState(TypedDict):
    labs: list[LabResult]
    flags: list[str]
    priority: str


def check(state: TriageState) -> dict:
    return {"flags": check_red_flags(state["labs"])}


def urgent(state: TriageState) -> dict:
    return {"priority": "urgent"}


def routine(state: TriageState) -> dict:
    return {"priority": "routine"}


def route(state: TriageState) -> str:
    return "urgent" if state["flags"] else "routine"


graph = StateGraph(TriageState)
graph.add_node("check", check)
graph.add_node("urgent", urgent)
graph.add_node("routine", routine)
graph.add_edge(START, "check")
graph.add_conditional_edges("check", route, ["urgent", "routine"])
graph.add_edge("urgent", END)
graph.add_edge("routine", END)
app = graph.compile()

print(app.invoke({"labs": [LabResult("estradiol", 5000, "pg/mL")]}))
