from langchain_groq import ChatGroq
from langchain_ollama import ChatOllama
from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver

from app.agent.prompts import SYSTEM_PROMPT
from app.config import settings

checkpointer = InMemorySaver()


def get_llm():
    if settings.LLM_PROVIDER == "local":
        return ChatOllama(
            model=settings.LLM_MODEL,
            base_url=settings.OLLAMA_BASE_URL,
            temperature=0,
            reasoning=False,
        )

    if not settings.GROQ_API_KEY:
        raise ValueError("GROQ_API_KEY is required when LLM_PROVIDER is not 'local'")

    return ChatGroq(
        model=settings.LLM_MODEL,
        api_key=settings.GROQ_API_KEY,
        temperature=0,
        reasoning_effort="low",
        max_tokens=800,
        max_retries=2,
    )


def create_agent_graph(tools):
    model = get_llm()

    agent = create_agent(
        model=model,
        tools=tools,
        system_prompt=SYSTEM_PROMPT,
        checkpointer=checkpointer,
    )

    return agent
