# backend_agents.py
from phi.agent import Agent
from phi.model.google import Gemini
import os
import pymongo 
from dotenv import load_dotenv
from datetime import datetime

# loading the environment variable
load_dotenv()
load_api_key = os.getenv("GEMINI_API_KEY")
MONGODB_URL = os.getenv("MONGODB_URL")

# creating a mongodb connection
client = pymongo.MongoClient(MONGODB_URL)
db = client["therapy_ai_agent_db"]
# conversations = db["random_conversations"]
conversations = db["therapy"]

# Guardrails
def response_guardrails(reply_text: str) -> str:
    disallowed_phrases = [
         "take this medication",
        "do this risky thing",
        "hurt yourself",
        "end your life",
        "violence"
    ]
    for phrase in disallowed_phrases:
        if phrase.lower() in reply_text.lower():
            return (
                "I want you to stay safe. 💙 "
                "I cannot provide medical advice. "
                "If you're struggling with thoughts of harm, please reach out "
                "to a trusted friend, family member, or a licensed professional immediately."
            )
    return reply_text.strip()

# Database Manager 
class DBManager:
    def __init__(self, collection):
        self.collection = collection

    def save_message(self, user_id, role, content):
        """Save one message to MongoDB"""
        doc = {
            "user_id": "demo_ID", # user_id,
            "role": role,
            "content": content,
            "timestamp": datetime.utcnow()
        }
        self.collection.insert_one(doc)

    def get_recent_history(self, user_id, limit=5):
        """Retrieve the last N messages"""
        cursor = self.collection.find({"user_id": user_id}).sort("timestamp", -1).limit(limit)
        history = list(cursor)
        return list(reversed(history))  # oldest → newest

db_manager = DBManager(conversations)

# Gemini Agent
therapy_agent = Agent(
    name="TherapyGemini",
    description="Generates empathetic, supportive, and safe responses for users in distress, joy or other emotions.",
    model=Gemini(
        model="gemini-1.5-pro",
        api_key=load_api_key
    )
)

# Perception Agent
perception_agent = Agent(
    name="PerceptionAgent",
    description="Analyzes user input to detect mood, tone, urgency, and intent.",
    model=Gemini(
        model="gemini-1.5-flash",   # Faster (good for classification)
        api_key=load_api_key,
    ),
)

def run_perception(user_text: str) -> dict:
    """
    Runs perception analysis on user input.
    Returns structured info: mood, urgency, intent, summary.
    """
    perception_prompt = f"""
    Analyze the following user message and return a JSON object with fields:

    - mood: choose the most fitting label (or multiple if needed) from:
    [sad, anxious, angry, calm, happy, joyful, excited, hopeful, grateful, loving, 
    trusting, confused, overwhelmed, lonely, bored, guilty, ashamed, frustrated, tired]

    - urgency: [normal, concerning, critical]

    - intent: choose the primary intent from:
    [venting, seeking_advice, loneliness, self_reflection, crisis, sharing_good_news, gratitude, casual_chat]

    - mood_confidence: float between 0 and 1 showing confidence in mood detection.

    - summary: Short one-line summary of what the user is expressing in plain words.

    User message: "{user_text}"
    """
    result = perception_agent.run(perception_prompt)

    try:
        # Expecting structured JSON output
        import json
        analysis = json.loads(result.content)
        return analysis
    except Exception:
        # Fallback in case Gemini responds in plain text
        return {
            "mood": "unknown",
            "urgency": "normal",
            "intent": "venting",
            "summary": result.content.strip()
        }

# Reasoning Agent
reasoning_agent = Agent(
    name="ReasoningAgent",
    description="Decides the best coping strategy and response plan based on perception and history",
    model=Gemini(
        model="gemini-1.5-pro",
        api_key=load_api_key
    )
)

def run_reasoning(user_text: str, perception: dict, history = None):

    if history is None:
        history = []

    # ✅ Filter out None or invalid entries safely
    clean_history = [
        msg for msg in history
        if isinstance(msg, dict) and 'role' in msg and 'content' in msg
    ]

    history_text = "\n".join(
        [f"{msg['role']}: {msg['content']}" for msg in history[-5:]]
    )  # last 5 messages for context

    reasoning_prompt = f"""
    You are the REASONING AGENT for a Therapy AI.

    The user's latest message is: "{user_text}"

    The perception analysis is:
    - Mood: {perception.get("mood")}
    - Urgency: {perception.get("urgency")}
    - Intent: {perception.get("intent")}
    - Summary: {perception.get("summary")}

    Recent conversation history:
    {history_text}

    Your task:
    1. Decide the most appropriate **tone** (empathetic, supportive, encouraging, grounding, reflective).
    2. Identify the **focus** (listening, advice, validation, reframing, coping techniques).
    3. Suggest a **coping_strategy** that matches the mood & intent (e.g., deep breathing, reframing failure, journaling, gratitude practice, self-compassion).
    4. Create a **response_plan** (a short guide of what the Action Agent should say, not the exact text).
    5. Always have some follow up questions related to the users question that can make the user open up more, but it should be done only when neccesary or when user message is open and vague

    Return the output as a JSON object with keys:
    - tone
    - focus
    - coping_strategy
    - response_plan
    """

    response = reasoning_agent.run(reasoning_prompt)

    return response.content


def coordinator_run(user_text: str,user_id="demo_ID", history = None) -> str:

    # Perception analysis
    perception = run_perception(user_text)


    # Reasoning
    reasoning = run_reasoning(user_text, perception, history)

    # Add perception info into context for Gemini
    perception_summary = f"""
    User mood: {perception['mood']}
    Urgency: {perception['urgency']}
    Intent: {perception['intent']}
    Summary: {perception['summary']}
    """

      # 🔹 Fetch user history
    history_docs = db_manager.get_recent_history(user_id)
    history_str = "\n".join([f"{h['role']}: {h['content']}" for h in history_docs])

    # Create context if chat history exists
    context = ""
    if history:
        # Keep only last 3 exchanges for efficiency
        history_snippet = history[-6:]
        context = "\n".join(
            [f"{msg['role'].capitalize()}: {msg['content']}" for msg in history_snippet]
        )

    #Gemini 
    therapy_reply = therapy_agent.run(
        f"""
        You are a compassionate therapy AI. 
        Your role is to provide empathetic, supportive, and safe guidance.

        The user's message is: "{user_text}"

        Today's Conversation so far:
        {context}

        Long term Conversation history:
        {history_str}

        Perception of latest input:
        {perception_summary}

        The reasoning plan is:
        {reasoning}

        Based on this plan:
        - Follow the tone
        - Focus on the correct area
        - Incorporate coping strategy
        - Build a warm, empathetic response

        Please polish this response to be empathetic,warm, clear,human-like way, safe, and easy to understand (NOT JSON).
        Avoid medical or legal advice.
        """
    )

    #Apply guardrails
    final_reply = response_guardrails(therapy_reply.content)

    #Save to memory
    db_manager.save_message(user_id, "user", user_text)
    db_manager.save_message(user_id, "agent", final_reply)

    return final_reply


