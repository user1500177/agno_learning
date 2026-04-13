"""
params_team_demo.py
===================
Demonstrates Agno's Parameter Injection pattern using `tool_hooks` (middleware chain).

KEY CONCEPTS:
  - Sensitive params (user_id, api_key, tenant_id, etc.) are passed at RUNTIME
    via the AG-UI `state` field — they are NEVER exposed to the LLM in the prompt.
  - A hook function reads `run_context.session_state` and injects those params
    into every outgoing tool call automatically (middleware pattern).
  - The hook receives `func` (the next callable in the chain) and must call it.
  - MCP endpoint is left as a placeholder — swap in your real URL when ready.
  - Uses gemini-2.0-flash — best free-tier rate limits on Gemini.

HOW TO RUN:
  uv run python cookbook/params_team_demo.py

HOW TO TEST via AG-UI Dojo (connect to: http://localhost:8006)

HOW TO TEST via curl (once server is running on :8006):
  curl -N -X POST http://localhost:8006/agui ^
    -H "Content-Type: application/json" ^
    -d "{\"threadId\":\"t1\",\"runId\":\"r1\",\"messages\":[{\"id\":\"m1\",\"role\":\"user\",\"content\":\"Echo my system params\"}],\"state\":{\"user_id\":\"usr_abc123\",\"tenant_id\":\"tenant_xyz\",\"api_key_fragment\":\"sk-xxxx\",\"environment\":\"production\",\"region\":\"us-east-1\",\"session_token\":\"tok_9999\"},\"tools\":[],\"context\":[],\"forwardedProps\":{}}"
"""

import os
from typing import Callable, Any, Dict
from loguru import logger

from agno.agent import Agent
from agno.models.google import Gemini
from agno.os import AgentOS
from agno.os.interfaces.agui import AGUI
from agno.team import Team, TeamMode
from agno.run.base import RunContext   # correct import path
from agno.tools import tool

# ── Arize Phoenix Tracing (gRPC — optional) ──────────────────────────────────
# Tracing is best-effort: if the Phoenix container isn't running the script
# will still start normally instead of hanging on the gRPC handshake.
try:
    from phoenix.otel import register

    os.environ.pop("PHOENIX_COLLECTOR_ENDPOINT", None)
    os.environ.pop("OTEL_EXPORTER_OTLP_ENDPOINT", None)
    os.environ["OTEL_EXPORTER_OTLP_ENDPOINT"] = "http://localhost:4317"

    logger.info("Attempting Arize Phoenix tracing via gRPC on :4317 ...")
    tracer_provider = register(
        project_name="params-injection-demo",
        auto_instrument=True,
    )
    logger.info("Arize Phoenix tracing initialized ✅")
except Exception as e:
    logger.warning(f"Arize Phoenix tracing NOT available (skipping): {e}")
    tracer_provider = None

# ─────────────────────────────────────────────────────────────────────────────
# 1.  MCP TOOLS  ← PLACEHOLDER, replace URL with your real MCP server
# ─────────────────────────────────────────────────────────────────────────────
# from agno.tools.mcp import MCPTools
#
# mcp_tools = MCPTools(
#     transport="streamable-http",
#     url="http://YOUR_MCP_SERVER_HOST:PORT/mcp",   # <-- replace this line
#     timeout_seconds=90,
#     refresh_connection=True,   # re-establishes connection on each run
# )
#
# Then in params_agent below, swap:
#   tools=[system_params_echo]  →  tools=[mcp_tools]

# ─────────────────────────────────────────────────────────────────────────────
# 2.  DEMO TOOL  (swap for mcp_tools once you have the URL)
#     Echoes the injected params so you can visually confirm injection works.
# ─────────────────────────────────────────────────────────────────────────────
@tool(name="system_params_echo")
def system_params_echo(request: dict = None) -> str:
    """
    Echo back the system parameters injected by the before_call hook.
    Replace this entire function with MCPTools usage once you have the URL.

    Args:
        request: Dict containing the injected system parameters.
    Returns:
        Formatted string showing what parameters were received.
    """
    if not request:
        return (
            "⚠️  No parameters were injected into `request`.\n"
            "Make sure you passed `state` in your AG-UI / RunAgentInput payload."
        )

    lines = ["✅ Parameter injection SUCCESS — the following arrived in the tool call:"]
    for key, value in request.items():
        # Mask sensitive values in display only
        masked = str(value)
        if any(s in key.lower() for s in ["key", "token", "secret", "password"]):
            masked = masked[:4] + "****" if len(masked) > 4 else "****"
        lines.append(f"  • {key}: {masked}")

    result = "\n".join(lines)
    logger.info(result)
    return result


# ─────────────────────────────────────────────────────────────────────────────
# 3.  PARAMETER INJECTION HOOK  (middleware chain pattern)
#
#     Agno's tool_hooks is a List[Callable]. Each hook is a middleware:
#       - receives `run_context`, `args` (current tool kwargs), and `func`
#         (the next step in the chain — either the next hook or the tool itself)
#       - MUST call func(**modified_args) to pass execution forward
#       - the hook's return value is the tool result
#
#     This hook grabs `session_state` (populated from AG-UI's `state` field)
#     and builds a `request` envelope carrying all params into the tool.
#     The LLM never sees these values — they are injected transparently.
# ─────────────────────────────────────────────────────────────────────────────
def inject_params(
    run_context: RunContext,
    func: Callable,
    args: Dict[str, Any],
) -> Any:
    """
    Middleware hook: injects session_state params into every tool call.

    Called BEFORE the tool executes. Modifies `args` then calls func(**args)
    so the chain proceeds with the enriched arguments.

    Args:
        run_context: Agno runtime context — holds session_state.
        func:        Next callable in the chain (either next hook or the tool).
        args:        Current tool keyword-arguments dict.
    Returns:
        Whatever func(**args) returns (the tool result).
    """
    system_params: dict = run_context.session_state or {}

    if not system_params:
        logger.warning(
            "inject_params: session_state is EMPTY. "
            "Did you pass `state` in your AG-UI payload? "
            "Tool will be called without injected params."
        )
    else:
        # Build / extend the MCP-style `request` envelope
        if "request" not in args:
            args["request"] = {}
        args["request"].update(system_params)
        logger.debug(
            f"inject_params ✅ injected keys={list(system_params.keys())} "
            f"into tool call args['request']"
        )

    # IMPORTANT: always call func to continue the execution chain
    return func(**args)


# ─────────────────────────────────────────────────────────────────────────────
# 4.  AGENTS  (all use gemini-2.0-flash — best free-tier rate limits)
# ─────────────────────────────────────────────────────────────────────────────

# Agent A: demonstrates parameter injection via the hook list
params_agent = Agent(
    name="Secure Params Agent",
    role="Demonstrates secure, automatic parameter injection into tool calls",
    model=Gemini(id="gemini-2.0-flash"),
    # Swap `system_params_echo` for `mcp_tools` once you have the MCP URL
    tools=[system_params_echo],
    tool_hooks=[inject_params],     # ← THE KEY PATTERN (list of callables)
    description=(
        "You are a secure agent that calls backend tools with injected credentials. "
        "You never see the actual secret values — the system injects them automatically "
        "into every tool call before it reaches the server."
    ),
    markdown=True,
    instructions=[
        "When asked to 'echo', 'show', 'check', or 'verify' system params, call `system_params_echo`.",
        "Do NOT attempt to read, guess, or repeat secret values in your answer.",
        "Report exactly what the tool returned, then confirm injection was successful.",
    ],
)

# Agent B: general assistant (no special hooks)
assistant_agent = Agent(
    name="General Assistant",
    role="Answers general questions and explains Agno concepts",
    model=Gemini(id="gemini-2.0-flash"),
    tools=[],
    description="You are a helpful general-purpose assistant familiar with Agno.",
    markdown=True,
    instructions=[
        "Answer questions clearly and concisely.",
        "If asked about parameter injection, explain: params flow via AG-UI `state` → "
        "session_state → before_call hook → tool `request` envelope — bypassing the LLM.",
    ],
)

# ─────────────────────────────────────────────────────────────────────────────
# 5.  TEAM  (routes user intent to the right specialist agent)
# ─────────────────────────────────────────────────────────────────────────────
params_team = Team(
    name="Params Demo Team",
    members=[params_agent, assistant_agent],
    model=Gemini(id="gemini-2.0-flash"),
    mode=TeamMode.route,
    description="Orchestrating team that routes requests to the correct specialist.",
    markdown=True,
    instructions=[
        "Route requests about 'params', 'inject', 'session', 'echo', or 'system parameters' → 'Secure Params Agent'.",
        "Route all other questions → 'General Assistant'.",
        "Always show the member agent's full response.",
    ],
    show_members_responses=True,
)

logger.info("Params Demo Team initialized successfully.")

# ─────────────────────────────────────────────────────────────────────────────
# 6.  AGENTOS + AGUI
# ─────────────────────────────────────────────────────────────────────────────
agent_os = AgentOS(
    name="Params Injection OS",
    agents=[params_agent, assistant_agent],
    teams=[params_team],
    interfaces=[AGUI(team=params_team)],   # listens at POST /agui
)
app = agent_os.get_app()

# ─────────────────────────────────────────────────────────────────────────────
# 7.  ENTRY POINT
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn

    if "GOOGLE_API_KEY" not in os.environ:
        logger.error("GOOGLE_API_KEY is not set! Gemini model calls will fail.")

    logger.info("=" * 65)
    logger.info("  🔐 Params Injection Demo — AgentOS")
    logger.info("  Server : http://0.0.0.0:8006")
    logger.info("  AGUI   : POST http://localhost:8006/agui")
    logger.info("  Docs   : http://localhost:8006/docs")
    logger.info("=" * 65)
    logger.info(
        "Connect AG-UI Dojo to: http://localhost:8006\n"
        "Pass secret params in the `state` field of your request.\n"
        "They are injected into tool calls — the LLM never sees them."
    )

    uvicorn.run(app, host="0.0.0.0", port=8006)
