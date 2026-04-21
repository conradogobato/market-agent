from typing import TypedDict

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from agent.mock import DEFAULT_SYSTEM_PROMPT, test_questions
from agent.react_agent import ReactAgent

from langchain_ollama import ChatOllama
from langchain.chat_models import init_chat_model
import time

from rich import print


class JudgeResponse(TypedDict):
    score1: int
    explanation1: str
    score2: int
    explanation2: str

def get_judge_prompt(question: str, response1: str, response2: str) -> str:
    judge_prompt = f"""Please act as an impartial judge and evaluate the quality 
    of the responses provided by two AI Assistants. You should 
    give me a score from 0 to 100 for each response, where 0 
    means the response is completely irrelevant or incorrect, and 100 
    means the response is perfect and fully addresses the user's question. 
    Please provide a brief explanation for each score you give.

    [User's question]: {question}

    [Start of the first assistant's response]
    {response1}
    [End of the first assistant's response]

    [Start of the second assistant's response]
    {response2}
    [End of the second assistant's response]
    """
    return judge_prompt

if __name__ == "__main__":
    judge_model = init_chat_model("gpt-4o-mini").with_structured_output(JudgeResponse)
    ollama_model = ChatOllama(model="llama3.1:latest")
    agent1 = ReactAgent.build_agent(model=ollama_model)
    agent2 = ReactAgent.build_agent(model="gpt-4o-mini")

    for question in test_questions:
        start_ag1 = time.perf_counter()
        response1 = agent1.invoke(
            {
                "messages": [
                    HumanMessage(content=question),
                ]
            },
        )
        end_ag1 = time.perf_counter()

        start_ag2 = time.perf_counter()
        response2 = agent2.invoke(
            {
                "messages": [
                    HumanMessage(content=question),
                ]
            },
        )
        end_ag2 = time.perf_counter()

        judge_response = judge_model.invoke(get_judge_prompt(question, response1["messages"][-1].content, response2["messages"][-1].content))

        print(
            f""""
            =============================
            Judge's evaluation for question:
            {question}
            =============================
            Llama3.1 Score: {judge_response['score1']}
            Explanation: {judge_response['explanation1']}
            Elapsed time: {end_ag1 - start_ag1:.6f} seconds
            =============================
            gpt-4o-Mini Score: {judge_response['score2']}
            Explanation: {judge_response['explanation2']}
            Elapsed time: {end_ag2 - start_ag2:.6f} seconds
            =============================
            """
        )


