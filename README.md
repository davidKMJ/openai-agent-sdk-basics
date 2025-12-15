# openai-agent-sdk-basics
![Static Badge](https://img.shields.io/badge/status-done-brightgreen?style=for-the-badge)
![Static Badge](https://img.shields.io/badge/type-learning_project-blue?style=for-the-badge)

Two Streamlit-driven agent demos built with the OpenAI Agents SDK: a ChatGPT-style assistant with tool use and MCP integrations, plus a voice-based customer support triage bot with specialist handoffs.

## How to Start

### Environment
- Python 3.13+
- uv (fast Python package manager) or pip
- git

### Quick Start

```bash
# Clone the repository
git clone https://github.com/davidKMJ/openai-agent-sdk-basics.git
cd openai-agent-sdk-basics

# ChatGPT-style clone
cd chatgpt-clone
uv sync
uv run streamlit run main.py

# Customer support voice agent
# cd ../customer-support-agent
# uv sync
# uv run streamlit run main.py

# Open in browser (if applicable)
# http://localhost:8501
```

Set `OPENAI_API_KEY` and `VECTOR_STORE_ID` in your environment (e.g., via `.env`) before running. The ChatGPT clone uploads files to the configured vector store for retrieval.

## Key Features
1. **Multi-tool assistant** - Chat with web search, file retrieval, image generation, code execution, and hosted MCP tools.
2. **Live status UI** - Streamed responses with per-tool status updates plus file/image inputs.
3. **Session persistence** - SQLite-backed chat history for continuity across runs.
4. **Voice support flow** - Transcription-driven customer support workflow with audio playback.
5. **Specialist handoffs** - Triage agent routes to billing, order, account, or technical specialists with guardrails and tool logging.

## Technical Stack
- **OpenAI Agents SDK** – agent runtime, streaming, guardrails, handoffs, and voice pipeline.
- **Streamlit** – interactive UI for chat and voice capture.
- **Python 3.13+** – core runtime for both demos.
- **uv** – dependency management and execution.
- **numpy** – audio buffer handling for voice responses.
- **sounddevice** – playback of streamed audio output.
- **pydantic** – typed models for context, guardrails, and handoff payloads.
- **python-dotenv** – load environment variables for API keys and vector store.
- **graphviz** – (ChatGPT clone) visualization utilities via `openai-agents[viz]`.

## Project Structure
```
openai-agent-sdk-basics/
├── chatgpt-clone/               # ChatGPT-style assistant with multi-tool and MCP support
│   ├── main.py                  # Streamlit UI, agent setup, tool streaming, file upload handling
│   ├── facts.txt                # Sample knowledge content for retrieval
│   ├── dummy_agent.ipynb        # Notebook for agent experimentation
│   └── pyproject.toml           # Dependencies for the chat assistant demo
├── customer-support-agent/      # Voice-driven customer support workflow with specialist agents
│   ├── main.py                  # Streamlit entrypoint, audio capture, session handling
│   ├── workflow.py              # Voice workflow wrapper around the triage agent
│   ├── my_agents/               # Triage plus billing, order, account, and technical specialists
│   ├── tools.py                 # Tool functions for diagnostics, billing, orders, and account ops
│   └── pyproject.toml           # Dependencies for the voice support demo
└── README.md                    # Project documentation
```

