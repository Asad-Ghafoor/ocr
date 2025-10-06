from langchain.agents import initialize_agent, AgentType
from app.langchain.extractors import tools, llm

agent_zero = initialize_agent(
    tools, llm, agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION, verbose=True
)
