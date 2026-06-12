from langgraph.graph import END, START, StateGraph

from app.agents.nodes import critic, diagnoser, explainer, patcher, reflector, validator
from app.schemas.state import PipelineState


def route_after_validator(state: PipelineState) -> str:
    if state.accepted:
        return "critic"
    return "reflector"


def route_after_reflector(state: PipelineState) -> str:
    if state.retry_count < 2:
        return "patcher"
    return "critic"


def build_graph():
    graph = StateGraph(PipelineState)

    graph.add_node("diagnoser", diagnoser)
    graph.add_node("patcher", patcher)
    graph.add_node("validator", validator)
    graph.add_node("reflector", reflector)
    graph.add_node("critic", critic)
    graph.add_node("explainer", explainer)

    graph.add_edge(START, "diagnoser")
    graph.add_edge("diagnoser", "patcher")
    graph.add_edge("patcher", "validator")

    graph.add_conditional_edges(
        "validator",
        route_after_validator,
        {
            "critic": "critic",
            "reflector": "reflector",
        }
    )

    graph.add_conditional_edges(
        "reflector",
        route_after_reflector,
        {
            "patcher": "patcher",
            "critic": "critic",
        }
    )

    graph.add_edge("critic", "explainer")
    graph.add_edge("explainer", END)

    return graph.compile()


def run_pipeline(state: PipelineState) -> PipelineState:
    app = build_graph()
    return app.invoke(state)
