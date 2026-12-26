
from langchain.agents import create_agent

from app.core.llm import get_llm
from app.agents.prompts import DATA_ANALYST_SYSTEM_PROMPT
from app.tools.statistics import STATISTICAL_TOOLS
from app.tools.dataset import DATASET_TOOLS


def create_data_analyst_agent():
    """Membuat DataPilot AI Data Analyst Agent."""

    model = get_llm()

    tools = [
        *STATISTICAL_TOOLS,
        *DATASET_TOOLS,
    ]

    agent = create_agent(
        model=model,
        tools=tools,
        system_prompt=DATA_ANALYST_SYSTEM_PROMPT,
    )

    return agent
