import os
import time
import traceback
from typing import TypedDict, Annotated, Literal, Generator

from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import ToolNode

from tools import ALL_TOOLS
from prompt import SYSTEM_PROMPT

from langchain_groq import ChatGroq

# ── LLM ───────────────────────────────────────────────────────────────────────
GROQ_API = os.getenv("GROQ_API_KEY", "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")

llm = ChatGroq(
    model="llama-3.1-8b-instant",
    temperature=0.1,
    api_key=GROQ_API,
)

llm_with_tools = llm.bind_tools(ALL_TOOLS)


# ── State ─────────────────────────────────────────────────────────────────────
class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


# ── Retry Helper ──────────────────────────────────────────────────────────────
def _is_rate_limit_error(e: Exception) -> bool:
    """Check if the exception is a Groq 429 rate-limit error."""
    msg = str(e).lower()
    return "429" in msg or "rate_limit_exceeded" in msg or "rate limit" in msg


def _invoke_with_retry(messages: list, max_retries: int = 4, base_wait: float = 15.0):
    """
    Call llm_with_tools.invoke() with exponential backoff on rate-limit errors.

    Waits:  attempt 1 → 15s
            attempt 2 → 30s
            attempt 3 → 60s
            attempt 4 → gives up and re-raises
    """
    for attempt in range(1, max_retries + 1):
        try:
            return llm_with_tools.invoke(messages)
        except Exception as e:
            if _is_rate_limit_error(e) and attempt < max_retries:
                wait = base_wait * (2 ** (attempt - 1))   # 15, 30, 60 …
                print(
                    f"[FinBot] ⚠️  Groq rate limit hit (attempt {attempt}/{max_retries}). "
                    f"Retrying in {wait:.0f}s…"
                )
                time.sleep(wait)
            else:
                raise   # non-rate-limit error, or out of retries → propagate


# ── Nodes ─────────────────────────────────────────────────────────────────────
def agent_node(state: AgentState) -> AgentState:
    # Keep last 10 messages to avoid context bloat
    recent   = state["messages"][-10:]
    messages = [SYSTEM_PROMPT] + recent
    response = _invoke_with_retry(messages)
    return {"messages": [response]}


def should_continue(state: AgentState) -> Literal["tools", "end"]:
    last = state["messages"][-1]
    if hasattr(last, "tool_calls") and last.tool_calls:
        return "tools"
    return "end"


# ── Build Graph ───────────────────────────────────────────────────────────────
def build_graph():
    memory    = MemorySaver()
    tool_node = ToolNode(ALL_TOOLS)

    graph = StateGraph(AgentState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", tool_node)

    graph.add_edge(START, "agent")
    graph.add_conditional_edges(
        "agent", should_continue,
        {"tools": "tools", "end": END},
    )
    graph.add_edge("tools", "agent")

    return graph.compile(checkpointer=memory), memory


workflow, memory = build_graph()
print("[FinBot] Graph compiled ✓")


# ── Normal chat ───────────────────────────────────────────────────────────────
def chat(message: str, thread_id: str = "default") -> str:
    """
    Run a full agent turn and return the final response as a string.
    All tool calls are resolved internally before returning.
    Retries automatically on Groq 429 rate-limit errors.
    """
    config = {"configurable": {"thread_id": thread_id}}
    try:
        result = workflow.invoke(
            {"messages": [HumanMessage(content=message)]},
            config=config,
        )
        return result["messages"][-1].content
    except Exception as e:
        if _is_rate_limit_error(e):
            print(f"[FinBot] Rate limit exhausted after all retries.\n{traceback.format_exc()}")
            return (
                "⚠️ FinBot is temporarily rate-limited by Groq. "
                "Please wait about a minute and try again, or upgrade your Groq plan for higher limits."
            )
        print(f"[FinBot ERROR]\n{traceback.format_exc()}")
        return f"Sorry, I ran into an error: {e}"


# ── Streaming chat ────────────────────────────────────────────────────────────
def chat_stream(message: str, thread_id: str = "default") -> Generator[str, None, None]:
    """
    Run a full agent turn (including all tool calls), then stream the final
    answer word-by-word for a typewriter effect in the UI.

    WHY THIS APPROACH:
    The previous version made a SECOND LLM call after the agent finished,
    asking it to "re-answer concisely based on tool results". That caused:

      1. Concatenated words  — llama3 tokeniser artefact on cold re-prompts
                               e.g. "HowcanIhelpyou" instead of "How can I help you"
      2. Lazy/short answers  — "I cannot provide advice" because the second
                               prompt lost the tool result context
      3. Stale index data    — LLM fell back to training data (2023 Nifty values)
                               instead of using the live get_index_price output

    FIX: Invoke the agent ONCE, let it resolve all tool calls, then take the
    final AIMessage content and yield it word-by-word. The streamed output is
    now guaranteed to be identical to what chat() returns.
    Retries automatically on Groq 429 rate-limit errors.
    """
    config = {"configurable": {"thread_id": thread_id}}
    try:
        # Run the full agentic loop — tools are called and results fed back
        result = workflow.invoke(
            {"messages": [HumanMessage(content=message)]},
            config=config,
        )

        final_content = result["messages"][-1].content

        if not final_content:
            yield "I was unable to generate a response. Please try again."
            return

        # ── Stream word-by-word for typewriter effect ──────────────────────
        # Split on spaces but reattach them so spacing looks natural in the UI
        words = final_content.split(" ")
        for i, word in enumerate(words):
            token = word if i == len(words) - 1 else word + " "
            yield token
            time.sleep(0.015)   # ~67 words/sec — adjust to taste

    except Exception as e:
        if _is_rate_limit_error(e):
            print(f"[FinBot] Rate limit exhausted after all retries.\n{traceback.format_exc()}")
            yield (
                "⚠️ FinBot is temporarily rate-limited by Groq. "
                "Please wait about a minute and try again, or upgrade your Groq plan for higher limits."
            )
        else:
            print(f"[FinBot STREAM ERROR]\n{traceback.format_exc()}")
            yield f"Sorry, I ran into an error: {e}"