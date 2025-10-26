# app.py
import streamlit as st
import random
from backend_agent import coordinator_run 

st.set_page_config(page_title="Therapy AI Chatbot", page_icon="🧠")

# --- Sticky Title with CSS ---
st.markdown(
    """
    <style>
        .fixed-header {
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            height: 70px;
            padding: 10px 16px;
            z-index: 1000;

            /* Center content */
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            text-align: center;
        }
        .fixed-header h1 {
            font-size: 24px;
            margin: 0;
        }
        .block-container {
            padding-top: 80px; /* Push content down so it doesn’t hide behind the header */
        }
    </style>
    <div class="fixed-header">
        <h1>🧠 Therapy AI Agent 💬</h1>
        <p style="margin:0; font-size:14px; color:gray;">Therapy AI Agent🧠💬</p>
    </div>
    """,
    unsafe_allow_html=True
)

st.title("Therapy AI Agent 🧠💬")
st.write("Talk to the AI to get empathetic, supportive guidance.")

# agent initial message
greetings = [
    "Hello 👋, I'm your Therapy AI. How are you feeling today?",
    "Hi there 🌸, I’m here to listen. What’s on your mind?",
    "Hey 🙏, it’s good to see you. How are you holding up?",
    "Welcome back 💬, let’s talk about how you’re feeling today.",
    "Hello friend 🌼, I’m here for you. How’s your day going?",
    "Hi 🌿, how are you doing emotionally right now?",
    "Hey 💙, I’m glad you’re here. What would you like to share?",
    "Good to see you 🌞. How are you feeling in this moment?",
    "Hi 🙋, you don’t have to go through this alone. What’s going on?",
    "Hello 💫, I’m here to support you. How are things with you?",
    "Hey 🌺, how’s your heart feeling today?",
    "Hi 🌻, it’s safe here to talk about anything on your mind.",
    "Welcome 🙌, I’m here whenever you’re ready to share.",
    "Hello 💕, I care about how you’re doing. How are you holding up?",
    "Hey 👂, I’m listening. What’s weighing on you?",
    "Hi 🌙, how are you feeling as you’re here today?",
    "Hello 💖, you’ve taken a great step by checking in. How are you?",
    "Hi friend 🤗, it’s okay to feel what you feel. What’s on your mind?",
    "Hey 🌹, let’s take this one step at a time. How are you today?",
    "Hi 🙏, I’m here to walk with you through your feelings.",
    "Hello 🌱, sometimes sharing helps lighten the load. How are you?",
    "Hi 💬, I’m ready to listen. How are you holding up?",
    "Hey 🌟, you matter. How’s your heart doing?",
    "Welcome 💌, you’re safe here. How’s your day going?",
    "Hello ☀️, I’m here with you. Want to talk about how you feel?",
    "Hi 🌈, I’m glad you reached out. What’s on your mind?",
    "Hey ✨, you’re not alone in this. How are you today?"
]


# Initialize session state for chat history
if 'messages' not in st.session_state:
    st.session_state.messages = [
        {"role": "agent", "content": random.choice(greetings)}
    ]

# Display previous messages
for message in st.session_state.messages:
    st.chat_message(message['role']).markdown(message['content'])

# User input field
user_input = st.chat_input('Enter you message')

# Displaying the prompt after clicking enter
if user_input:
    # display prompt 
    st.chat_message('user').markdown(user_input) 

    # store the user input in the session state
    st.session_state.messages.append({'role': 'user', 'content': user_input})

    # Get agent response
    # response = coordinator_run(user_input)
    response = coordinator_run(user_input, st.session_state.messages)

    # Save agent message
    st.session_state.messages.append({"role": "agent", "content": response})

    # Clear input box
    st.session_state["input_box"] = "clear"
    
    # display agent response 
    st.chat_message('agent').markdown(response)

    # Rerun to display updated messages
    # st.rerun()
