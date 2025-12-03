# backend.py

from langgraph.graph import StateGraph, START, END, add_messages
from langchain_google_genai import ChatGoogleGenerativeAI
from typing import TypedDict, Annotated
from langgraph.graph.message import BaseMessage
from langchain_core.messages import HumanMessage, AIMessage
from langgraph.checkpoint.sqlite import SqliteSaver
import sqlite3
import os

# ✅ Set your API key
os.environ['GOOGLE_API_KEY'] = 'AIzaSyB8du31T_IfbT5L61IjOr8T2HpgaINNk7I'

# ✅ Initialize LLM
model = ChatGoogleGenerativeAI(
    model='gemini-1.5-flash',
    temperature=0.2,
    google_api_key=os.environ['GOOGLE_API_KEY']
)

# ✅ Define State
class ChatState(TypedDict):
    message: Annotated[list[BaseMessage], add_messages]

# ✅ Node function
def chat(state: ChatState):
    messages = state['message']
    response = model.invoke(messages).content
    return {"message": messages + [AIMessage(content=response)]}

# ✅ SQLite Database
connection = sqlite3.connect(database="chatbot.db", check_same_thread=False)
checkpointer = SqliteSaver(conn=connection)

# ✅ Build Graph
graph = StateGraph(ChatState)
graph.add_node("message", chat)
graph.add_edge(START, "message")
graph.add_edge("message", END)

chatbot = graph.compile(checkpointer=checkpointer)

# ✅ Terminal mode (only runs if you call `python backend.py` directly)
if __name__ == "__main__":
    thread_id = "1"
    while True:
        user_input = input("Ask me anything... ")
        if user_input.strip().lower() in ["quit", "exit", "byee"]:
            print("AI: Goodbye 👋")
            break

        config = {"configurable": {"thread_id": thread_id}}

        # ✅ Proper streaming
        full_response = ""
        for message_chunk, metadata in chatbot.stream(
            {"message": [HumanMessage(content=user_input)]},
            config=config,
            stream_mode="messages",
        ):
            if message_chunk.content:
                print(message_chunk.content, end="", flush=True)
                full_response += message_chunk.content
        print("\n")  # new line after response

    # ✅ Show stored checkpoints (conversation memory)
    
    def retrive_all_threads():
        all_threads = set()
        for checkpoint in checkpointer.list(None):
            print(checkpoint.config['configurable']['thread_id'])
        return list(all_threads)