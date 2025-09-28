from langgraph.graph import StateGraph, END
from newagents.transcript_agent import transcript_agent
from newagents.embedding_agent import embedding_agent
from newagents.summary_agent import summary_agent
from typing import TypedDict, Optional, Dict, Any


# ------------------------
# Define Typed State
# ------------------------
class GraphState(TypedDict):
    video_id: str
    transcript: Optional[str]
    video_text: Optional[str]
    summary: Optional[str]
    status: str  # "success" | "failed" | "embedding_done" | "completed"
    error: Optional[str]


# ------------------------
# Build Workflow
# ------------------------
def build_summary_workflow():
    builder = StateGraph(GraphState)

    # Add agents (nodes)
    builder.add_node("fetch_transcript", transcript_agent)
    builder.add_node("generate_embeddings", embedding_agent)
    builder.add_node("summarize_transcript", summary_agent)

    # Entry point
    builder.set_entry_point("fetch_transcript")

    # Conditional edge: if transcript missing, stop
    def should_stop(state: GraphState) -> bool:
        return state.get("status") == "failed"

    builder.add_conditional_edges(
        "fetch_transcript",
        should_stop,
        {True: END, False: "generate_embeddings"}
    )

    # Normal edges
    builder.add_edge("generate_embeddings", "summarize_transcript")
    builder.add_edge("summarize_transcript", END)

    # Compile and return
    return builder.compile()
