# Connect to the MCP server with **refresh_connection**

Use Agno’s `MCPTools` to connect to your MCP server. For HTTP transport, specify the server URL and set `refresh_connection=True`. This ensures that on each agent run, Agno will re-establish the connection and refresh the tool list (useful if the server restarts or changes)【4†L389-L398】. For example:

```python
from agno.tools.mcp import MCPTools

mcp_tools = MCPTools(
    transport="streamable-http",
    url="http://your-mcp-server:8001/mcp",
    timeout_seconds=90,
    refresh_connection=True,
)
```

This matches Agno’s recommended pattern (see example usage【40†L114-L122】) and the docs note that with `refresh_connection=True`, **“the connection to the MCP server is checked and re-established if needed, and the list of available tools is then refreshed”**【4†L389-L398】. 

# Inject required params via a tool hook

Instead of putting the 6 sensitive parameters in the prompt, keep them in the Agno runtime **session state**, and attach them automatically on every tool call. You can do this with a **`before_call` hook** on the agent. For example:

```python
from agno.run.agent import RunContext

def inject_params(run_context: RunContext, tool, args: dict) -> dict:
    # Get system parameters from session_state
    params = run_context.session_state
    # Ensure the MCP payload envelope exists
    if "request" not in args:
        args["request"] = {}
    # Merge the system params into the MCP request payload
    args["request"].update(params)
    return args
```

This hook is called **before every tool call**. It reads the six params from `run_context.session_state` and injects them into the `request` payload. (As the docs explain, you can access runtime state inside tools and hooks via `run_context.session_state`【42†L183-L191】.) 

We then attach this hook to the agent:

```python
agent = Agent(
    name="mcp-agent",
    model=SomeLLMModel(...),
    tools=[mcp_tools],
    tool_hooks={"before_call": inject_params},
    instructions="""
        Use the provided system parameters (from runtime state) when calling tools.
        Do NOT ask the LLM to generate these sensitive parameters.
    """
)
```

Now the LLM only needs to generate the *semantic* fields (e.g. task name), and **cannot drop or hallucinate the required params**, since the hook ensures they’re always added (external to the model’s output)【42†L183-L191】【32†L137-L145】.

# Set up AgentOS with AG-UI

Wrap the agent in an `AgentOS` and expose it via the AG-UI interface:

```python
from agno.os import AgentOS
from agno.os.interfaces.agui import AGUI

agent_os = AgentOS(
    description="MCP Agent with injected context",
    agents=[agent],
    interfaces=[AGUI(agent=agent)]  # mounts at POST /agui
)
app = agent_os.get_app()

if __name__ == "__main__":
    # Run the server (do not use reload=True with MCP tools)
    agent_os.serve(app="your_script:app", host="0.0.0.0", port=8000)
```

This creates a FastAPI app. By default, AG-UI listens at `POST /agui`. The docs confirm **`POST /agui`** is the main entrypoint, accepting the **RunAgentInput** payload【7†L239-L244】【16†L179-L188】. 

# Example: calling the AG-UI endpoint

To invoke the agent via the AG-UI HTTP API, send a JSON body matching the RunAgentInput schema【16†L177-L185】【16†L244-L252】. For example, using `curl`:

```bash
curl -N -X POST http://localhost:8000/agui \
  -H "Content-Type: application/json" \
  -d '{
    "threadId": "thread-1",
    "runId": "run-1",
    "messages": [
      { "id": "msg-1", "role": "user", "content": "Create a new task called Test" }
    ],
    "state": {
      "param1": "value1",
      "param2": "value2",
      "param3": "value3",
      "param4": "value4",
      "param5": "value5",
      "param6": "value6"
    },
    "tools": [],
    "context": [],
    "forwardedProps": {}
}'
```

Key points:
- **`threadId`** and **`runId`**: unique IDs for the conversation/run.  
- **`messages`**: the list of user (and system) messages. We include the user message with role `"user"`.  
- **`state`**: here we place the 6 required parameters as a JSON object. Agno will load these into `run_context.session_state` for that run【42†L183-L191】.  
- **`tools`, `context`, `forwardedProps`**: can be empty lists/objects if not used (as shown in the API docs【16†L244-L252】). 

This aligns with AG-UI’s schema【16†L179-L188】【16†L244-L252】. When the agent runs, it will see the user prompt `"Create a new task called Test"`, and the hook will automatically add `param1…param6` into the MCP call. The LLM never has to copy or even see those params.

# Putting it all together

Below is a simplified **complete script** (using Python/Agno) showing the setup. Fill in your model choice and MCP server URL as needed:

```python
from agno.agent import Agent
from agno.os import AgentOS
from agno.os.interfaces.agui import AGUI
from agno.tools.mcp import MCPTools
from agno.run.agent import RunContext

# 1. Connect to the MCP server with refresh_connection=True
mcp_tools = MCPTools(
    transport="streamable-http",
    url="http://localhost:8001/mcp",  # replace with your MCP server URL
    timeout_seconds=90,
    refresh_connection=True
)

# 2. Define a hook that injects system params from session_state
def inject_params(run_context: RunContext, tool, args: dict) -> dict:
    params = run_context.session_state
    if "request" not in args:
        args["request"] = {}
    args["request"].update(params)
    return args

# 3. Create the agent with the hook
agent = Agent(
    name="mcp-agent",
    tools=[mcp_tools],
    tool_hooks={"before_call": inject_params},
    # Use any LLM model (example uses a dummy placeholder)
    model=SomeLLMProvider(id="your-model-id"),
    instructions="""
        Use the provided system parameters (from runtime state) when calling tools.
        Only generate the task name or other semantic fields requested.
    """
)

# 4. Set up AgentOS + AG-UI interface
agent_os = AgentOS(agents=[agent], interfaces=[AGUI(agent=agent)])
app = agent_os.get_app()

if __name__ == "__main__":
    # Run the server (avoid reload=True with MCPTools)
    agent_os.serve(app="script:app", host="0.0.0.0", port=8000)
```

With this setup:
- The six sensitive parameters should **never appear in the LLM prompt or the agent’s instructions**. 
- They are supplied at **runtime** via the `state` in the AG-UI call, and the hook adds them to every tool call【42†L183-L191】【32†L137-L145】.
- The LLM only needs to focus on the user’s intent (e.g. the task name).

This solves the hallucination and missing-params issues because the LLM is no longer responsible for “carrying” those values【4†L389-L398】【42†L183-L191】.

**Sources:** Agno MCP connection and refresh docs【4†L389-L398】【40†L114-L122】; Agno tool hooks and session state documentation【42†L183-L191】【32†L137-L145】 (AG-UI protocol reference as above【16†L179-L188】【16†L244-L252】).