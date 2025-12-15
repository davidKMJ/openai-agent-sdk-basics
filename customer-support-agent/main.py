import dotenv, os

dotenv.load_dotenv()

from openai import OpenAI
import asyncio
import streamlit as st
from agents import (
    Runner,
    SQLiteSession,
    InputGuardrailTripwireTriggered,
    OutputGuardrailTripwireTriggered,
)
from agents.voice import AudioInput, VoicePipeline
from models import UserAccountContext
from my_agents.triage_agent import triage_agent
import time
import numpy as np
import wave, io
from workflow import CustomWorkflow
import sounddevice as sd


client = OpenAI()

user_account_ctx = UserAccountContext(
    customer_id=1,
    name="David",
    tier="basic",
)

VECTOR_STORE_ID = os.getenv("VECTOR_STORE_ID")

if "session" not in st.session_state:
    st.session_state["session"] = SQLiteSession(
        "chat-history",
        "customer-support-agent-memory.db",
    )
session = st.session_state["session"]

if "agent" not in st.session_state:
    st.session_state["agent"] = triage_agent


def convert_audio(audio_input):
    audio_data = audio_input.read()
    with wave.open(io.BytesIO(audio_data), "rb") as wav_file:
        audio_frames = wav_file.readframes(-1)
    return np.frombuffer(
        audio_frames,
        dtype=np.int16,
    )


async def run_agent(audio_input):

    with st.chat_message("assistant"):
        status_container = st.status("Processing...")

    try:

        audio_array = convert_audio(audio_input)
        audio = AudioInput(buffer=audio_array)

        workflow = CustomWorkflow(user_account_ctx)
        pipeline = VoicePipeline(workflow=workflow)

        status_container.update(label="Processing...")

        result = await pipeline.run(audio)

        player = sd.OutputStream(
            samplerate=24000,
            channels=1,
            dtype=np.int16,
        )
        player.start()

        status_container.update(label="Completed.", state="complete")

        async for event in result.stream():
            if event.type == "voice_stream_event_audio":
                player.write(event.data)

    except InputGuardrailTripwireTriggered:
        st.write("I can't help you with that.")

    except OutputGuardrailTripwireTriggered:
        st.write("Can't show you that answer.")


audio_input = st.audio_input("")

if audio_input:

    with st.chat_message("human"):
        st.audio(audio_input)
    asyncio.run(run_agent(audio_input))

with st.sidebar:

    reset = st.button("Reset memory")
    if reset:
        asyncio.run(session.clear_session())

    st.write(asyncio.run(session.get_items()))
