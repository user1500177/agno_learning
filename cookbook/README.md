# Agno OS Cookbook: Advanced Teams Orchestrator

This directory contains `teams_flow.py`, which is an advanced cookbook recipe demonstrating **Multi-Agent Orchestration**.

## What is `teams_flow.py`?

While a basic script uses a single Agent to process everything, `teams_flow.py` showcases Agno's powerful `Team` routing topology. 
In this script, you will discover the following structure:
- **Member 1: The Investment Analyst**. Hooked up to `YFinanceTools` and explicitly prompted to be a numbers-oriented financial expert. It uses the `gemini-2.5-flash` model.
- **Member 2: The Web Researcher**. Hooked up to `DuckDuckGoTools` and prompted to scrape text for real-time news data. It uses the highly optimized `gemini-2.5-flash-lite` model.
- **The Orchestrator: Financial Advisory Team**. This is not an agent, but a `Team` construct utilizing `mode=TeamMode.route`. It uses the intelligent `gemini-2.5-pro` model to digest the user's initial prompt, decide which of the two specialized members should act on it, dispatch the work, and synthesize everything together into a final report.
- **AGUI Integration**: The `Team` construct is wrapped elegantly in `AgentOS(..., interfaces=[AGUI(team=financial_team)])`, allowing it to plug-and-play natively with Agno's hosted OS UI.

### Why use this over a single agent?
Single agents struggle with tool bloat and context misalignment. By utilizing specialized sub-agents running on cheaper or faster models, and a single intelligent router, you achieve higher accuracy and cleaner architecture at scale.

---

## How to Run the Team Flow

Before running, ensure you have ran `uv sync` in the root `AGNO-OS` directory to install `yfinance` and `duckduckgo-search`.

### Step 1: Export Keys
You need an active Gemini API key accessible to the environment.
**PowerShell:**
```powershell
$env:GOOGLE_API_KEY="YOUR_API_KEY"
```

**CMD:**
```cmd
set GOOGLE_API_KEY=YOUR_API_KEY
```

### Step 2: Start the Team Server
Invoke the python script utilizing your environment:

```powershell
uv run python teams_flow.py
```
*(If your terminal is located in the root `AGNO-OS` directory rather than the cookbook, the command is `uv run python cookbook/teams_flow.py`)*

### Step 3: Connect the User Interface!
Once the server states `"Starting Financial Advisory TeamOS Backend on port 8000..."`:
1. Open your browser to [os.agno.com](https://os.agno.com/)
2. Navigate to the local connection panel.
3. Input `http://localhost:8000` as your target backend. 
4. Begin chatting with your multi-agent team directly through the dashboard! The UI will automatically populate with the topology provided via `AGUI(team=...)`.
