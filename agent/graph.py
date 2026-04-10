from langgraph.graph import StateGraph, START, END
from agent.state import AgentState
from agent.nodes import identify_intent_node, invoke_tool_node, synthesize_answer_node, handle_error_node

builder = StateGraph(AgentState)

builder.add_node("identify_intent", identify_intent_node)
builder.add_node("invoke_tool", invoke_tool_node)
builder.add_node("synthesize_answer", synthesize_answer_node)
builder.add_node("handle_error", handle_error_node)

builder.add_edge(START, "identify_intent")

def route_after_intent(state: AgentState) -> str:
    if state.get("error") or not state.get("country_name"):
        return "handle_error"
    if not state.get("requested_fields"):
        return "handle_error"
    return "invoke_tool"

def route_after_tool(state: AgentState) -> str:
    if state.get("error"):
        return "handle_error"
    return "synthesize_answer"

builder.add_conditional_edges(
    "identify_intent",
    route_after_intent,
    {
        "invoke_tool": "invoke_tool",
        "handle_error": "handle_error"
    }
)

builder.add_conditional_edges(
    "invoke_tool",
    route_after_tool,
    {
        "synthesize_answer": "synthesize_answer",
        "handle_error": "handle_error"
    }
)

builder.add_edge("synthesize_answer", END)
builder.add_edge("handle_error", END)

graph = builder.compile()

async def run_agent(user_question: str) -> dict:
    initial_state = AgentState(
        user_query=user_question,
        country_name=None,
        requested_fields=[],
        raw_api_data=None,
        filtered_data=None,
        error=None,
        error_type=None,
        final_answer=None,
        source_url=None
    )
    result = await graph.ainvoke(initial_state)
    return {
        "answer": result.get("final_answer"),
        "country": result.get("country_name"),
        "fields_used": result.get("requested_fields", []),
        "source": result.get("source_url"),
        "error": result.get("error")
    }
