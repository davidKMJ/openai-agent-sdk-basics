import dotenv, os

dotenv.load_dotenv()

from openai import OpenAI
import asyncio
import streamlit as st
import base64
from agents import (
    Agent,
    Runner,
    SQLiteSession,
    WebSearchTool,
    FileSearchTool,
    ImageGenerationTool,
    CodeInterpreterTool,
    HostedMCPTool,
)
from agents.mcp.server import MCPServerStdio

client = OpenAI()

VECTOR_STORE_ID = os.getenv("VECTOR_STORE_ID")

if "session" not in st.session_state:
    st.session_state["session"] = SQLiteSession(
        "chat-history",
        "chat-gpt-clone-memory.db",
    )
session = st.session_state["session"]

status_supported_types = [
    "web_search_call",
    "file_search_call",
    "image_generation_call",
    "code_interpreter_call",
    "mcp_call",
    "mcp_list_tools",
]


def update_status(status_container, event):

    status_messages = {
        "response.web_search_call.completed": ("✅ Web search completed.", "complete"),
        "response.web_search_call.in_progress": (
            "🔍 Starting web search...",
            "running",
        ),
        "response.web_search_call.searching": (
            "🔍 Web search in progress...",
            "running",
        ),
        "response.file_search_call.completed": (
            "✅ File search completed.",
            "complete",
        ),
        "response.file_search_call.in_progress": (
            "🗂️ Starting file search...",
            "running",
        ),
        "response.file_search_call.searching": (
            "🗂️ File search in progress...",
            "running",
        ),
        "response.image_generation_call.generating": (
            "🎨 Drawing image...",
            "running",
        ),
        "response.image_generation_call.in_progress": (
            "🎨 Drawing image...",
            "running",
        ),
        "response.image_generation_call.completed": (
            "✅ Drawing image completed.",
            "complete",
        ),
        "response.mcp_call.completed": (
            "⚒️ Called MCP tool",
            "complete",
        ),
        "response.mcp_call.failed": (
            "⚒️ Error calling MCP tool",
            "complete",
        ),
        "response.mcp_call.in_progress": (
            "⚒️ Calling MCP tool...",
            "running",
        ),
        "response.mcp_list_tools.completed": (
            "⚒️ Listed MCP tools",
            "complete",
        ),
        "response.mcp_list_tools.failed": (
            "⚒️ Error listing MCP tools",
            "complete",
        ),
        "response.mcp_list_tools.in_progress": (
            "⚒️ Listing MCP tools",
            "running",
        ),
        "response.code_interpreter_call.completed": ("🤖 Ran code.", "complete"),
        "response.code_interpreter_call.in_progress": (
            "🤖 Running code...",
            "complete",
        ),
        "response.code_interpreter_call.interpreting": (
            "🤖 Running code...",
            "complete",
        ),
        "response.completed": (" ", "complete"),
    }

    if event in status_messages:
        label, state = status_messages[event]
        status_container.update(label=label, state=state)


async def paint_history():
    messages = await session.get_items()
    prev_text_placeholder = None
    for message in messages:
        if "role" in message:
            if prev_text_placeholder:
                if message["role"] == "user":
                    prev_text_placeholder.write(message["content"])
                else:
                    if message["type"] == "message":
                        prev_text_placeholder.write(message["content"][0]["text"])
                prev_text_placeholder = None
            else:
                with st.chat_message(message["role"]):
                    if message["role"] == "user":
                        content = message["content"]
                        if isinstance(content, str):
                            st.write(content.replace("$", "\$"))
                        elif isinstance(content, list):
                            for part in content:
                                if "image_url" in part:
                                    st.image(part["image_url"])
                    else:
                        if message["type"] == "message":
                            st.write(message["content"][0]["text"].replace("$", "\$"))
        if "type" in message and message["type"] in status_supported_types:
            with st.chat_message("assistant"):
                status_container = st.status("", expanded=False)
                update_status(status_container, f"response.{message['type']}.completed")
                if message["type"] == "code_interpreter_call":
                    st.code(message["code"])
                if message["type"] == "image_generation_call":
                    st.image(base64.b64decode(message["result"]))
                prev_text_placeholder = st.empty()


asyncio.run(paint_history())


async def run_agent(message):
    yfinance_server = MCPServerStdio(
        params={"command": "uvx", "args": ["mcp-yahoo-finance"]},
        cache_tools_list=True,
        client_session_timeout_seconds=30,
    )

    timezone_server = MCPServerStdio(
        params={
            "command": "uvx",
            "args": ["mcp-server-time", "--local-timezone=America/New_York"],
        }
    )

    async with yfinance_server, timezone_server:
        agent = Agent(
            mcp_servers=[yfinance_server, timezone_server],
            name="ChatGPT Clone",
            instructions="""
            You are a helpful assistant.

            You have access to the followign tools:
                - Web Search Tool: Use this when the user asks a questions that isn't in your training data. 
                Use this tool when the users asks about current or future events, when you think you don't know the answer, try searching for it in the web first.
                - File Search Tool: Use this tool when the user asks a question about facts related to themselves. Or when they ask questions about specific files.
                - Image Generation Tool: Use this tool when the user asks you to generate an image.
                - Code Interpreter Tool: Use this tool when you need to write and run code to answer the user's question.
            """,
            tools=[
                WebSearchTool(),
                FileSearchTool(
                    vector_store_ids=[VECTOR_STORE_ID],
                    max_num_results=3,
                ),
                ImageGenerationTool(
                    tool_config={
                        "type": "image_generation",
                        "quality": "high",
                        "output_format": "jpeg",
                        "partial_images": 1,
                    }
                ),
                CodeInterpreterTool(
                    tool_config={
                        "type": "code_interpreter",
                        "container": {
                            "type": "auto",
                        },
                    }
                ),
                HostedMCPTool(
                    tool_config={
                        "type": "mcp",
                        "server_url": "https://mcp.context7.com/mcp",
                        "server_label": "Context7",
                        "server_description": "Use this to get the docs from software projects.",
                        "require_approval": "never",
                    }
                ),
            ],
        )
        with st.chat_message("assistant"):
            beginning_container = st.empty()
            code_placeholder = st.empty()
            image_placeholder = st.empty()
            text_placeholder = st.empty()
            code_response = ""
            response = ""

            stream = Runner.run_streamed(
                agent,
                message,
                session=session,
            )

            async for event in stream.stream_events():
                if event.type == "raw_response_event":
                    if event.data.type in [
                        f"response.{status_supported_type}.in_progress"
                        for status_supported_type in status_supported_types
                    ]:
                        with beginning_container:
                            status_container = st.status("", expanded=False)
                    if event.data.type in [
                        f"response.{status_supported_type}.{status_supported_type_status}"
                        for status_supported_type in status_supported_types
                        for status_supported_type_status in [
                            "completed",
                            "searching",
                            "in_progress",
                            "interpreting",
                            "failed",
                        ]
                    ]:
                        update_status(status_container, event.data.type)

                    if event.data.type == "response.output_text.delta":
                        response += event.data.delta
                        text_placeholder.write(response.replace("$", "\$"))

                    if (
                        event.data.type
                        == "response.image_generation_call.partial_image"
                    ):
                        image = base64.b64decode(event.data.partial_image_b64)
                        image_placeholder.image(image)

                    if event.data.type == "response.code_interpreter_call_code.delta":
                        code_response += event.data.delta
                        code_placeholder.code(code_response)
    st.rerun()


prompt = st.chat_input(
    "Enter your message here", accept_file=True, file_type=["txt", "jpg", "jpeg", "png"]
)

if prompt:
    for file in prompt.files:
        if file.type.startswith("text/"):
            with st.status("⏳ Uploading file...") as status:
                uploaded_file = client.files.create(
                    file=(file.name, file.getvalue()),
                    purpose="user_data",
                )
                status.update(label="⏳ Attaching file...")
                client.vector_stores.files.create(
                    vector_store_id=VECTOR_STORE_ID,
                    file_id=uploaded_file.id,
                )
                status.update(label="✅ File uploaded", state="complete")
        elif file.type.startswith("image/"):
            with st.status("⏳ Uploading image...") as status:
                file_bytes = file.getvalue()
                base64_data = base64.b64encode(file_bytes).decode("utf-8")
                data_uri = f"data:{file.type};base64,{base64_data}"
                asyncio.run(
                    session.add_items(
                        [
                            {
                                "role": "user",
                                "content": [
                                    {
                                        "type": "input_image",
                                        "detail": "auto",
                                        "image_url": data_uri,
                                    }
                                ],
                            }
                        ]
                    )
                )
                status.update(label="✅ Image uploaded", state="complete")
            with st.chat_message("human"):
                st.image(data_uri)

    if prompt.text:
        with st.chat_message("human"):
            st.write(prompt.text)
        asyncio.run(run_agent(prompt.text))

with st.sidebar:

    reset = st.button("Reset memory")
    if reset:
        asyncio.run(session.clear_session())

    st.write(asyncio.run(session.get_items()))
