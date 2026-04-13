import os
from loguru import logger

from agno.agent import Agent
from agno.models.google import Gemini
from agno.tools.duckduckgo import DuckDuckGoTools
from agno.os import AgentOS
from agno.os.interfaces.agui import AGUI

# ---------------------------------------------------------------------------
# 0. Setup Arize Phoenix Tracing (gRPC on port 4317)
# ---------------------------------------------------------------------------
from phoenix.otel import register

# Ensure no environment conflict
os.environ.pop("PHOENIX_COLLECTOR_ENDPOINT", None)
os.environ["OTEL_EXPORTER_OTLP_ENDPOINT"] = "http://localhost:4317"

logger.info("Initializing Arize Phoenix tracing via gRPC on :4317")
tracer_provider = register(
    project_name="reasoning-agent-demo",
    auto_instrument=True,
)

# ---------------------------------------------------------------------------
# 1. Setup the Reasoning Agent
#    - reasoning=True: Enables Agno's ReAct (Reason and Act) framework.
#    - Gemini Model: Uses 2.5 Flash for rapid thought generation.
# ---------------------------------------------------------------------------
reasoning_agent = Agent(
    name="Deep Thinker",
    role="A web-enabled assistant that breaks down problems logically.",
    model=Gemini(id="gemini-2.5-flash"),
    tools=[DuckDuckGoTools()],
    # CORE FEATURE: Enable reasoning to see intermediate multi-step thoughts
    reasoning=True,
    markdown=True,
    description="You are a brilliant researcher. You think step-by-step before acting.",
    instructions=[
        "Always start by explaining your plan for the query.",
        "Search the web only when necessary to gather factual context.",
        "Reflect on the gathered information before providing a final answer.",
    ]
)

logger.info("Reasoning Agent initialized.")

# ---------------------------------------------------------------------------
# 2. Integrate into AgentOS for the Local UI
#    - AGUI: Exposes the agent events (including reasoning) to the frontend.
# ---------------------------------------------------------------------------
agent_os = AgentOS(
    name="Reasoning OS",
    agents=[reasoning_agent],
    interfaces=[AGUI(agent=reasoning_agent)],
)
app = agent_os.get_app()

if __name__ == "__main__":
    import uvicorn
    if "GOOGLE_API_KEY" not in os.environ:
        logger.error("GOOGLE_API_KEY is not set! Model calls will fail.")
    
    logger.info("Starting Reasoning Agent OS on http://0.0.0.0:8005 ...")
    logger.info("To see reasoning events, connect your Agno UI to this URI.")
    # Port 8004 for the Reasoning Sample
    uvicorn.run(app, host="0.0.0.0", port=8005)
