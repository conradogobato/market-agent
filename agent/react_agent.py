import json

from agent.tools import get_product_from_db

from .mock import DEFAULT_SYSTEM_PROMPT
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.agents.middleware import wrap_tool_call
from langchain_core.messages import ToolMessage
from langgraph.checkpoint.base import BaseCheckpointSaver


load_dotenv()


@wrap_tool_call
def print_args(request, handler):
    return handler(request)


def _normalize_content(content):
    if isinstance(content, str):
        return content

    if isinstance(content, list):
        parts = []

        for item in content:
            if isinstance(item, str):
                parts.append(item)
                continue

            if isinstance(item, dict) and item.get("text"):
                parts.append(item["text"])

        return "\n".join(parts)

    return str(content or "")


def _extract_products(messages):
    found = []
    collecting = False

    for message in reversed(messages):
        if isinstance(message, ToolMessage) and message.name == "get_product_from_db":
            collecting = True

            try:
                product = json.loads(_normalize_content(message.content))
            except (TypeError, json.JSONDecodeError):
                continue

            if isinstance(product, dict) and product.get("name"):
                found.append(
                    {
                        "name": product.get("name"),
                        "price": product.get("price"),
                        "market": product.get("market"),
                    }
                )
            continue

        if collecting:
            break

    return list(reversed(found))


class ReactAgentApp:
    def __init__(self, agent):
        self.agent = agent

    def invoke(self, *args, **kwargs):
        result = self.agent.invoke(*args, **kwargs)
        result["products_from_db"] = _extract_products(result.get("messages") or [])
        result["waiting_approval"] = False
        return result

    def __getattr__(self, name):
        return getattr(self.agent, name)


class ReactAgent:
    @staticmethod
    def build_agent(
        checkpointer: BaseCheckpointSaver | bool | None = None, model: str = "gpt-4o-mini"
    ):
        agent = create_agent(
            model=model,
            system_prompt=DEFAULT_SYSTEM_PROMPT,
            checkpointer=checkpointer,
            tools=[get_product_from_db],
            middleware=[print_args],
        )
        return ReactAgentApp(agent)
