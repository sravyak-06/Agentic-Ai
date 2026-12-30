Agentic Ai Lab Experiments this repository is about the creation of agents
# Agentic AI

A collection of nine Python projects exploring LLM agents, retrieval, tool use, and API-based applications.

- `custom_chatbot/`: Flask chatbot that answers questions about uploaded documents and websites using Google Gemini and Chroma.
- `exp1_Routing_Agent/` and `exp2_Student_helper/`: Groq-powered agents that classify campus or student queries and route them to suitable handlers.
- `exp3_retrieval_agent/` and `exp4_self_correction_agent/`: A campus-guidelines RAG agent and an agent that generates and revises code.
- `exp5_Multi_rag/` and `exp6_Multi_Agent/`: Multi-document campus RAG and a multi-agent research workflow.
- `exp7_web_lookup_agent/` and `exp8/`: Agents for weather, news, and university lookups, including a FastAPI service.

Each project has its own dependencies and run instructions. Copy the relevant `.env.example` to `.env` and add API keys locally; never commit `.env` files.
