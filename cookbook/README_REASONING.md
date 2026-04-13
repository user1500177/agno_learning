# Agno Cookbook: Reasoning Agent with Local UI

This cookbook demonstrates how to build and observe a **Reasoning Agent** using Agno's `reasoning=True` capability, Gemini models, and the Agno Agent UI.

## Core Concepts

- **Reasoning (`reasoning=True`)**: Unlike standard agents that jump straight to a tool or response, a reasoning agent utilizes a "ReAct" (Reasoning + Acting) loop. It generates intermediate thoughts, plans its tool usage, and evaluates its own logic before finalizing a response.
- **AGUI Interface**: By using `AGUI(agent=reasoning_agent)`, the agent streams specific `ReasoningStarted`, `ReasoningStep`, and `ReasoningCompleted` events. These are captured and rendered in a "Thinking..." dropdown in the Agno UI.
- **Arize Phoenix Tracing**: All reasoning steps are also captured as spans in Arize Phoenix (via gRPC on Port 4317), providing a deep technical look at the latency and content of each "thought".

## Prerequisites

1. **Agno OS Backend Dependencies**: Installed via `uv sync` from the root directory.
2. **Node.js**: Required to run the local `agent-ui`.
3. **Google API Key**: Set in your environment.

## How to Run

### Step 1: Start the Reasoning Backend
Execute the script from this directory:
```powershell
uv run python reasoning_sample.py
```
*Port:* `8004`

### Step 2: Start the Local Agent UI
You can use the provided setup script in the `scripts/` directory:
```bash
bash ../scripts/setup_ui.sh
```
*Port:* `3000`

### Step 3: Connect and Interact
1. Open your browser to `http://localhost:3000`.
2. In the connection settings, point the Local Server to `http://localhost:8004`.
3. Ask a complex query, for example:
   > "How many people live in Tokyo, and what is the current weather there? Give me a quick summary."
4. **Observe the Reasoning**: You will see a "Thinking..." indicator in the chat window. Click it to expand and see the agent's internal reasoning process!

### Step 4: Deep Dive Tracing
Open `http://localhost:6006` (Phoenix UI) to see the full telemetry trace of the agent's reasoning chain.
