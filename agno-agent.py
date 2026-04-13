import os
from phoenix.otel import register
from agno.agent import Agent
from agno.db.sqlite import SqliteDb
from agno.models.google import Gemini
from agno.os import AgentOS
from agno.tools.mcp import MCPTools

# 1. Setup Arize Phoenix Tracing (gRPC)
os.environ["OTEL_EXPORTER_OTLP_ENDPOINT"] = "http://localhost:4317"

tracer_provider = register(
    project_name="agno-mcp-agent",
    auto_instrument=True,
)

# 2. Setup Agno Agent
agno_assist = Agent(
    name="Agno Assist",
    model=Gemini(id="gemini-2.5-flash"),
    db=SqliteDb(db_file="agno.db"),
    tools=[MCPTools(url="https://docs.agno.com/mcp")],
    add_datetime_to_context=True,
    add_history_to_context=True,
    num_history_runs=3,
    markdown=True,
)

# 3. Setup AgentOS Backend UI
agent_os = AgentOS(agents=[agno_assist])
app = agent_os.get_app()

if __name__ == "__main__":
    import uvicorn
    print("Starting Agno OS Backend UI on port 8000...")
    # Keeping the original port for this baseline script
    uvicorn.run(app, host="0.0.0.0", port=8000)