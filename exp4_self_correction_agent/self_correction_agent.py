import os
from pathlib import Path
from typing import TypedDict
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, END
load_dotenv(dotenv_path=Path(__file__).parent / ".env")
llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0, api_key=os.getenv("GROQ_API_KEY")) 
class AgentState(TypedDict):
    question: str
    code: str
    attempt: int
    has_error: bool
def generate_node(state):
    response = llm.invoke(f"Write ONLY Python code to solve: {state['question']}")
    return {**state, "code": response.content, "attempt": state["attempt"] + 1}
def check_node(state):
    low = state["code"].lower()
    has_error = "traceback" in low or "error" in low
    return {**state, "has_error": has_error}
def revise_node(state):
    response = llm.invoke(f"Fix this code:\n{state['code']}")
    return {**state, "code": response.content, "attempt": state["attempt"] + 1}
def route(state):
    return "revise" if state["has_error"] and state["attempt"] <= 2 else "end"
graph = StateGraph(AgentState)
graph.add_node("generate", generate_node)
graph.add_node("check", check_node)
graph.add_node("revise", revise_node)
graph.set_entry_point("generate")
graph.add_edge("generate", "check")
graph.add_conditional_edges("check", route, {"revise": "revise", "end": END})
graph.add_edge("revise", "check")
agent = graph.compile()
def main():
    print("Self-Correction Coding Agent")
    while True:
        q = input("Ask a coding question: ")
        if q.strip().lower() == "exit":
            break
        result = agent.invoke({"question": q, "code": "", "attempt": 1, "has_error": False})
        print(f"[Final Code]\n{result['code']}")
if __name__ == "__main__":
    main()