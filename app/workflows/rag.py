from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from app.retrieval.store import retrieve
from app.workflows.mcp_tools import answer_with_mcp


class RagState(TypedDict, total=False):
    question: str
    system_prompt: str
    sources: list[dict]
    answer: str
    mcp_tools_used: list[str]


def build_rag_graph():
    def retrieve_context(state: RagState) -> dict:
        return {"sources": retrieve(state["question"])}

    async def generate_answer(state: RagState) -> dict:
        context = "\n\n".join(
            f"Source: {item['source']}\n{item['text']}"
            for item in state.get("sources", [])
        )
        if not context:
            context = "No matching local documents were found."
        answer, tools_used = await answer_with_mcp(
            state["question"], context, state.get("system_prompt", "")
        )
        return {"answer": answer, "mcp_tools_used": tools_used}

    graph = StateGraph(RagState)
    graph.add_node("retrieve", retrieve_context)
    graph.add_node("answer", generate_answer)
    graph.add_edge(START, "retrieve")
    graph.add_edge("retrieve", "answer")
    graph.add_edge("answer", END)
    return graph.compile()


rag_graph = build_rag_graph()
