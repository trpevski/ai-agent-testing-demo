from langgraph.graph import END

from .state import AgentState

EDGES = {
    "plan": ["validate", "retry"],
    "validate": ["authorize"],
    "authorize": ["approval"],
    "approval": ["execute", "wait"],
    "wait": ["execute"],
    "execute": ["handle", "retry"],
    "retry": ["plan", "execute"],
    "handle": [],
}


def route(state: AgentState) -> str:
    return state["next_node"] or END
