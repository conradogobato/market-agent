from typing import Annotated, Literal, Sequence, TypedDict

from dotenv import load_dotenv

from langgraph.graph import StateGraph, START, END, add_messages
from langgraph.types import Command
from langgraph.checkpoint.base import BaseCheckpointSaver

from langchain_core.messages import BaseMessage, SystemMessage, AIMessage
from langchain.chat_models import init_chat_model
from langchain.tools import tool
from agent.tools import get_product_from_db


load_dotenv()

class Products(TypedDict):
    products: list[str]

class IndProduct(TypedDict):
    name: str | None
    price: float | None
    market: str | None


class AgentState(TypedDict, total=False):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    products_from_db: list[dict]
    detected_products: list[dict]
    waiting_approval: bool


# Nodes
def router(state: AgentState) -> Command[Literal["human_approval", "extract_products"]]:
    if state.get("waiting_approval", False):
        return Command(goto="human_approval")
    return Command(goto="extract_products")

def extract_products(state):
    extractor = init_chat_model("gpt-4o-mini").with_structured_output(Products)
    products = extractor.invoke([
        SystemMessage(content="Tente extrair os produtos, caso não haja, retorne uma lista vazia."),
        *state["messages"]
    ])

    if not products["products"]:
        return Command(
            update={"detected_products": []},
            goto="chat_response"
        )

    return Command(
        update={"detected_products": products["products"]},
        goto="search_products"
    )

def search_products(state):
    found = []

    for product in state["detected_products"]:
        item = get_product_from_db.invoke(product)
        if item and item.get("name"):
            found.append(item)

    if not found:
        return Command(
            update={
                "products_from_db": [],
                "messages": [AIMessage(content="Produto não encontrado no banco de dados.")]
            },
            goto=END
        )

    return Command(
        update={
            "products_from_db": found,
            "waiting_approval": True,
        },
        goto="ask_human"
    )

def chat_response(state):
    llm = init_chat_model("gpt-4o-mini")
    out = llm.invoke(state["messages"])
    return Command(
        update={"messages": [out]},
        goto=END
    )


def ask_human(state: AgentState) -> Command[Literal["__end__"]]:
    products = state.get("products_from_db", [])
    message = AIMessage(
        content=(
            f"Os produtos buscados com base no que você pediu foram: "
            f"{', '.join([product['name'] for product in products])}. "
            f"Esses são os produtos que você queria? Responda 'sim' ou 'nao'."
        )
    )
    return Command(
        update={"messages": [message]},
        goto=END
    )


def human_approval(state: AgentState) -> Command[Literal["generate_response", "__end__"]]:
    answer = state["messages"][-1].content.strip().lower()

    if answer in {"nao", "não"}:
        return Command(
            update={
                "products_from_db": [],
                "waiting_approval": False,
                "messages": [
                    AIMessage(
                        content="Ok, vamos tentar extrair os produtos novamente. Por favor, seja mais específico ou reformule a lista/receita/procedimento."
                    )
                ],
            },
            goto=END
        )

    if answer in {"sim", "s"}:
        return Command(
            update={"waiting_approval": False},
            goto="generate_response"
        )

    return Command(
        update={
            "messages": [
                AIMessage(content="Por favor, responda apenas com 'sim' ou 'nao'.")
            ]
        },
        goto=END
    )


def generate_response(state: AgentState) -> Command[Literal["__end__"]]:
    llm = init_chat_model("gpt-4o-mini")
    out = llm.invoke([
        SystemMessage(
            content=f"Com base nos produtos encontrados: {state.get('products_from_db', [])}, gere uma resposta para o usuário."
        ),
        *state["messages"]
    ])

    return Command(
        update={"messages": [out]},
        goto=END
    )


# Graph
graph = StateGraph(AgentState)
graph.add_node("router", router)
graph.add_node("extract_products", extract_products)
graph.add_node("search_products", search_products)
graph.add_node("chat_response", chat_response)
graph.add_node("ask_human", ask_human)
graph.add_node("human_approval", human_approval)
graph.add_node("generate_response", generate_response)

graph.add_edge(START, "router")

def build_agent(
    checkpointer: BaseCheckpointSaver | bool | None = None,
):
    return graph.compile(checkpointer=checkpointer)
