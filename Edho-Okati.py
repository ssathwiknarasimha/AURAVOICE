import streamlit as st
from google import genai
from google.genai import types
import requests
from streamlit_mic_recorder import mic_recorder
import time

# --- 1. CONFIGURATION ---
GEMINI_API_KEY = "AIzaSyCOA9t32jCKtk7nzMWeQAWND3GOmy7JwkM"
MURF_API_KEY = "ap2_98fa2251-7302-4616-95c8-81821ef4e2fb"
MODEL_ID = "gemini-2.5-flash-lite" # More stable for hackathons
MURF_VOICE_ID = "en-US-marcus" 

client = genai.Client(api_key=GEMINI_API_KEY)

st.set_page_config(page_title="AuraVoice Debug", page_icon="🎙️", layout="wide")

# --- 2. THE UI ---
st.markdown("""
    <style>
    .stApp { background: #0e1117; color: white; }
    .status-box { padding: 10px; border-radius: 10px; margin-bottom: 10px; border: 1px solid #333; }
    </style>
    """, unsafe_allow_html=True)

st.title("🎙️ AuraVoice Live Debug")

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

# --- 3. SYSTEM DIAGNOSTICS (Sidebar) ---
with st.sidebar:
    st.header("🔍 Connection Status")
    mic_status = st.empty()
    ai_status = st.empty()
    voice_status = st.empty()
    mic_status.info("🎤 Mic: Waiting...")
    ai_status.info("🧠 AI: Ready")
    voice_status.info("🎙️ Voice: Ready")

# --- 4. THE INTERACTION ---
col1, col2 = st.columns([1, 1])

with col1:
    st.write("### Step 1: Speak")
    audio_input = mic_recorder(
        start_prompt="✨ CLICK TO SPEAK",
        stop_prompt="🛑 STOP & PROCESS",
        key='aura_recorder'
    )

with col2:
    st.write("### Step 2: Aura's Response")
    if audio_input:
        mic_status.success("🎤 Mic: Audio Captured!")
        
        # TRANSCRIPTION
        with st.spinner("AI is listening..."):
            try:
                response = client.models.generate_content(
                    model=MODEL_ID,
                    contents=[
                        types.Part.from_bytes(data=audio_input['bytes'], mime_type="audio/wav"),
                        "Transcribe this exactly."
                    ]
                )
                user_text = response.text.strip()
                ai_status.success("🧠 AI: Text Understood")
                st.chat_message("user").write(user_text)
            except Exception as e:
                st.error(f"AI Transcription Failed: {e}")
                user_text = None

        # REASONING & VOICE
        if user_text:
            with st.spinner("Thinking & Speaking..."):
                # 1. Get Reasoning
                res = client.models.generate_content(model=MODEL_ID, contents=user_text)
                ai_reply = res.text
                
                # 2. Get Murf Audio
                payload = {"voiceId": MURF_VOICE_ID, "text": ai_reply, "format": "MP3"}
                headers = {"api-key": MURF_API_KEY, "Content-Type": "application/json"}
                audio_res = requests.post("https://api.murf.ai/v1/speech/generate", json=payload, headers=headers)
                
                if audio_res.status_code == 200:
                    voice_status.success("🎙️ Voice: Audio Generated")
                    st.chat_message("assistant").write(ai_reply)
                    st.audio(audio_res.json().get("audioFile") or audio_res.json().get("encodedAudio"), autoplay=True)
                else:
                    st.error("Murf AI failed to generate voice. Check credits.")