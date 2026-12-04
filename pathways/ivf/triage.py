import operator
from typing import Annotated, TypedDict

from anthropic import AsyncAnthropic
from langgraph.graph import END, START, StateGraph
from langfuse import get_client
from temporalio import activity

from pathways.ivf.activities import MODEL
from pathways.ivf.models import LabResult
from pathways.ivf.red_flags import check_red_flags
from pathways.ivf.trends import get_lab_trend

TRIAGE_PROMPT = (
    "You write short triage notes about synthetic IVF labs for a fertility doctor. "
    "Use the tools to get the trend of every test and the red flags. "
    "State only facts the tools return. Never add your own interpretation, "
    "and never recommend doses, treatment changes, or diagnoses. "
    "Write two to four plain sentences."
)

TOOLS = [
    {
        "name": "get_lab_trend",
        "description": "Get all results for one lab test, oldest first, and the change since the previous result.",
        "input_schema": {
            "type": "object",
            "properties": {"test_name": {"type": "string", "description": "e.g. estradiol"}},
            "required": ["test_name"],
        },
    },
    {
        "name": "check_red_flags",
        "description": "Check all of the patient's labs against the clinic's fixed safety limits.",
        "input_schema": {"type": "object", "properties": {}},
    },
]


class TriageState(TypedDict):
    labs: list[LabResult]
    messages: Annotated[list, operator.add]
    stop_reason: str


async def ask_claude(state: TriageState) -> dict:
    client = AsyncAnthropic(max_retries=0)
    response = await client.messages.create(
        model=MODEL,
        max_tokens=4000,
        system=TRIAGE_PROMPT,
        tools=TOOLS,
        messages=state["messages"],
    )
    return {
        "messages": [{"role": "assistant", "content": response.content}],
        "stop_reason": response.stop_reason,
    }


def run_tools(state: TriageState) -> dict:
    results = []
    for block in state["messages"][-1]["content"]:
        if block.type != "tool_use":
            continue
        print("Claude called:", block.name, block.input)
        if block.name == "get_lab_trend":
            output = get_lab_trend(state["labs"], block.input["test_name"])
        elif block.name == "check_red_flags":
            output = "\n".join(check_red_flags(state["labs"])) or "No red flags"
        else:
            output = f"Unknown tool: {block.name}"
        results.append({"type": "tool_result", "tool_use_id": block.id, "content": output})
    return {"messages": [{"role": "user", "content": results}]}


def route(state: TriageState) -> str:
    return "run_tools" if state["stop_reason"] == "tool_use" else END


graph = StateGraph(TriageState)
graph.add_node("ask_claude", ask_claude)
graph.add_node("run_tools", run_tools)
graph.add_edge(START, "ask_claude")
graph.add_conditional_edges("ask_claude", route, ["run_tools", END])
graph.add_edge("run_tools", "ask_claude")
triage_agent = graph.compile()


@activity.defn
async def triage_labs(labs: list[LabResult]) -> str:
    tests = ", ".join(sorted({lab.test_name.lower() for lab in labs}))
    question = {"role": "user", "content": f"Write a triage note. Tests on file: {tests}"}

    with get_client().start_as_current_observation(as_type="span", name="triage-labs") as span:
        span.update(input=question["content"])
        state = await triage_agent.ainvoke(
            {"labs": labs, "messages": [question]},
            {"recursion_limit": 10},
        )
        note = "".join(block.text for block in state["messages"][-1]["content"] if block.type == "text")
        span.update(output=note, metadata={"stop_reason": state["stop_reason"]})

    if state["stop_reason"] != "end_turn" or not note:
        raise ValueError(f"Triage did not finish (stop_reason: {state['stop_reason']})")
    return note
