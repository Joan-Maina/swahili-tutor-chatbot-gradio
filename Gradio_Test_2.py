import os
import openai
import gradio as gr
from gtts import gTTS
from dotenv import load_dotenv
import tempfile
# Generate reply + audio
import re

# Load OpenAI API key
load_dotenv()
openai.api_key = os.getenv("OPENAI_API_KEY")

# System prompt
system_prompt = """
You are an interactive Swahili language chatbot for Grade Six learners in Kenya. 
Respond only with a simple Swahili sentence based on the topic/question. 
Do not include English translations or explanations in the reply.
"""

# Transcribe audio using Whisper
def transcribe_audio(audio_file):
    if audio_file is None:
        return ""
    audio_file = open(audio_file, "rb")
    transcript = openai.Audio.transcribe("whisper-1", audio_file)
    return transcript["text"]

def swahili_chatbot(message, history):
    # Prepare messages for OpenAI
    messages = [{"role": "system", "content": system_prompt}]
    for user, bot in history:
        messages.append({"role": "user", "content": user})
        messages.append({"role": "assistant", "content": bot})
    messages.append({"role": "user", "content": message})

    # Get response from OpenAI
    response = openai.ChatCompletion.create(
        model="gpt-3.5-turbo",
        messages=messages
    )
    
    reply = response.choices[0].message.content.strip()
    history.append((message, reply))

    # 🔍 Check if user asked for pronunciation
    if "pronounce" in message.lower():
        # Extract Swahili line (assumes starts with "Swahili:")
        match = re.search(r"Swahili:\s*(.+)", reply)
        swahili_text = match.group(1).strip() if match else reply

        # Generate audio
        tts = gTTS(text=swahili_text, lang='sw')
        audio_file = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
        tts.save(audio_file.name)
        audio_path = audio_file.name
    else:
        audio_path = None  # No audio unless asked

    return history, reply, history, gr.update(value=""), audio_path

# Gradio UI
with gr.Blocks() as demo:
    chatbot = gr.Chatbot()
    msg = gr.Textbox(
    label="Ask me something",
    placeholder="Type your Swahili question and press Enter...",
    lines=1,
    show_label=False
)
    
    # mic = gr.Audio(source="microphone", type="filepath", label="🎤 Speak instead", interactive=True)
    state = gr.State([])
    last_reply = gr.State("")

    send = gr.Button("Send")
    audio = gr.Audio(label="Swahili Pronunciation", autoplay=True)

 # Text input
    msg.submit(swahili_chatbot, [msg, state], [chatbot, last_reply, state, msg, audio])
    send.click(swahili_chatbot, [msg, state], [chatbot, last_reply, state, msg, audio])

    mic = gr.Microphone(label="🎤 Speak instead", type="filepath")

    mic.change(
        lambda audio, hist: swahili_chatbot(transcribe_audio(audio), hist),
        inputs=[mic, state],
        outputs=[chatbot, last_reply, state, msg, audio]
    )


# Gradio Interface
interface = gr.ChatInterface(
    fn=swahili_chatbot,
    type="messages",
    title="Swahili Learning Chatbot",
    description="Ask me anything about Swahili. I can help with translations, grammar, and vocabulary.",
)

demo.launch()
