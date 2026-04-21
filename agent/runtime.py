from __future__ import annotations

import os
from langgraph.checkpoint.postgres import PostgresSaver
from agent.react_agent import ReactAgent

DB_URI = os.getenv("AGENT_MEMORY_DATABASE_URL") or os.getenv("DATABASE_URL")

_checkpointer_cm = None
_checkpointer = None
_app = None

def get_app():
    global _checkpointer_cm, _checkpointer, _app

    if _app is not None:
        return _app

    if not DB_URI:
        raise RuntimeError("Configure AGENT_MEMORY_DATABASE_URL ou DATABASE_URL.")

    _checkpointer_cm = PostgresSaver.from_conn_string(DB_URI)
    _checkpointer = _checkpointer_cm.__enter__()
    _checkpointer.setup()

    _app = ReactAgent.build_agent(checkpointer=_checkpointer)
    return _app

def close_app():
    global _checkpointer_cm, _checkpointer, _app

    if _checkpointer_cm is not None:
        _checkpointer_cm.__exit__(None, None, None)
        _checkpointer_cm = None
        _checkpointer = None
        _app = None