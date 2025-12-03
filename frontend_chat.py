import streamlit as st
from backend import chatbot , retrive_all_threads
from langchain_core.messages import HumanMessage, AIMessage
import uuid

# ********************************************************* Utility Functions **********************************************

def generate_thread_id():
    return str(uuid.uuid4())

def reset_chat():
    new_thread_id = generate_thread_id()
    st.session_state["thread_id"] = new_thread_id
    st.session_state["message_history"] = []
    st.session_state["chat_threads"][new_thread_id] = []  # start fresh thread

def load_conversation(thread_id):
    state = chatbot.get_state(config={"configurable": {"thread_id": thread_id}})
    return state.values.get("message", [])  # ✅ use correct key


# ************************************************************ Session State ******************************************************

# Conversation history
if "message_history" not in st.session_state:
    st.session_state["message_history"] = []

# Active thread ID
if "thread_id" not in st.session_state:
    st.session_state["thread_id"] = generate_thread_id()

# Store all chat threads {thread_id: [messages]}
if "chat_threads" not in st.session_state:
    st.session_state["chat_threads"] = retrive_all_threads()
    st.session_state["chat_threads"].setdefault(st.session_state["thread_id"], [])
# ************************************************************ Sidebar UI ************************************************************

st.sidebar.title("LangGraph Chatbot")

# Reset chat when user clicks "New Chat"
if st.sidebar.button("New Chat"):
    reset_chat()

st.sidebar.header("My Conversations")

for thread_id in list(st.session_state["chat_threads"].keys())[::-1]:
    if st.sidebar.button(str(thread_id)):
        st.session_state["thread_id"] = thread_id
        messages = load_conversation(thread_id)

        temp_messages = []
        for msg in messages:
            if isinstance(msg, HumanMessage):
                role = "user"
            elif isinstance(msg, AIMessage):
                role = "AI"
            else:
                role = "system"
            temp_messages.append({"role": role, "content": msg.content})

        st.session_state["message_history"] = temp_messages    


# ************************************************************ Main UI ****************************************************************

# Title
st.title("💬 AI Chatbot (LangGraph + Gemini)")

# Display chat history
for message in st.session_state["message_history"]:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# User input
user_input = st.chat_input("Type your message here...")

if user_input:
    # Save user message
    user_msg = {"role": "user", "content": user_input}
    st.session_state["message_history"].append(user_msg)
    st.session_state["chat_threads"][st.session_state["thread_id"]].append(user_msg)

    with st.chat_message("user"):
        st.markdown(user_input)

    # Prepare config
    config = {"configurable": {"thread_id": st.session_state["thread_id"]}}

    # Stream AI response
    with st.chat_message("AI"):
        def response_generator():
            for message_chunk, metadata in chatbot.stream(
                {"message": [HumanMessage(content=user_input)]},   # ✅ FIX: use "message"
                config=config,
                stream_mode="messages",
            ):
                if message_chunk.content:
                    yield message_chunk.content  # <-- yield partial text to Streamlit

        ai_message = st.write_stream(response_generator())

    # Save AI message (full final response)
    ai_msg = {"role": "AI", "content": ai_message}
    st.session_state["message_history"].append(ai_msg)
    st.session_state["chat_threads"][st.session_state["thread_id"]].append(ai_msg)
