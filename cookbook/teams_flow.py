import os
from loguru import logger

from agno.agent import Agent
from agno.models.google import Gemini
from agno.tools.yfinance import YFinanceTools
from agno.tools.duckduckgo import DuckDuckGoTools
from agno.os import AgentOS

# Agno's new orchestrator standard
from agno.team import Team, TeamMode
from agno.os.interfaces.agui import AGUI

# ---------------------------------------------------------------------------
# 0. Setup Arize Phoenix Tracing (gRPC)
# ---------------------------------------------------------------------------
from phoenix.otel import register

# Clear any conflicting env vars
os.environ.pop("PHOENIX_COLLECTOR_ENDPOINT", None)
os.environ.pop("OTEL_EXPORTER_OTLP_ENDPOINT", None)

# For a local Phoenix container using gRPC, standard port is 4317
# Arize Phoenix's `register` function will use this for OTLP gRPC.
os.environ["OTEL_EXPORTER_OTLP_ENDPOINT"] = "http://localhost:4317"

logger.info("Initializing Arize Phoenix tracing via gRPC on :4317")
tracer_provider = register(
    project_name="agno-mcp-agent",
    auto_instrument=True,
)

logger.info("Agno team-flow starting up...")

# ---------------------------------------------------------------------------
# 1. Investment Analyst Agent — gemini-2.5-flash
# ---------------------------------------------------------------------------
analyst_agent = Agent(
    name="Investment Analyst",
    role="Analyzes financial data and stock metrics",
    model=Gemini(id="gemini-2.5-flash"),
    tools=[YFinanceTools(
        enable_stock_price=True,
        enable_analyst_recommendations=True,
        enable_company_info=True
    )],
    description="You are a seasoned investment analyst. Use financial tools to analyze stock data.",
    markdown=True,
    instructions=["Provide actionable insights based on the financial data.", "Use tools to gather accurate stock prices."]
)

# ---------------------------------------------------------------------------
# 2. Web Research Agent — gemini-2.5-flash-lite
# ---------------------------------------------------------------------------
research_agent = Agent(
    name="Web Researcher",
    role="Searches the web for latest news and context",
    model=Gemini(id="gemini-2.5-flash-lite"), 
    tools=[DuckDuckGoTools()],
    description="You are a brilliant web researcher searching for the latest company and market news.",
    markdown=True,
    instructions=["Always search for the most recent news.", "Summarize findings clearly and factually."]
)

# ---------------------------------------------------------------------------
# 3. Financial Advisory Team — gemini-2.5-pro
# ---------------------------------------------------------------------------
financial_team = Team(
    name="Financial Advisory Team",
    members=[analyst_agent, research_agent],
    model=Gemini(id="gemini-2.5-pro"),
    mode=TeamMode.route,
    description="You are a top-tier financial advisory team orchestrator.",
    markdown=True,
    instructions=[
        "You are an intelligent router that directs multi-part questions to the specialized agents.",
        "Use the Web Researcher for context/news.",
        "Use the Investment Analyst for financial metrics.",
        "Synthesize the knowledge into a single cohesive response.",
    ],
    show_members_responses=True
)

# ---------------------------------------------------------------------------
# 4. Integrate into AgentOS with AGUI
# ---------------------------------------------------------------------------
agent_os = AgentOS(
    name="Financial OS",
    agents=[analyst_agent, research_agent],
    teams=[financial_team],
    interfaces=[AGUI(team=financial_team)],
)
app = agent_os.get_app()

if __name__ == "__main__":
    import uvicorn
    if "GOOGLE_API_KEY" not in os.environ:
        logger.error("GOOGLE_API_KEY environment variable is not set!")
    
    logger.info("Starting Financial Advisory TeamOS on http://0.0.0.0:8003 ...")
    uvicorn.run(app, host="0.0.0.0", port=8003)
