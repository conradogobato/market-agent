from __future__ import annotations

import json

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET
from django.views.decorators.http import require_POST
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from agent.mock import DEFAULT_SYSTEM_PROMPT
from agent.runtime import get_app, close_app

from .models import Product


@require_GET
def health(request):
    return JsonResponse({"ok": True})


@require_GET
def products(request):
    term = (request.GET.get("q") or "").strip()
    market = (request.GET.get("market") or "").strip()

    try:
        limit = int(request.GET.get("limit") or 50)
    except ValueError:
        limit = 50
    limit = max(1, min(limit, 200))

    qs = Product.objects.all().order_by("-collected_at")
    if term:
        qs = qs.filter(name__icontains=term)
    if market:
        qs = qs.filter(market__iexact=market)

    items = [
        {
            "id": p.id,
            "name": p.name,
            "price": str(p.price),
            "market": p.market,
            "collected_at": p.collected_at.isoformat() if p.collected_at else None,
        }
        for p in qs[:limit]
    ]
    return JsonResponse({"count": len(items), "items": items})


@csrf_exempt
@require_POST
def chat(request):
    try:
        payload = json.loads((request.body or b"{}").decode("utf-8"))
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    message = (payload.get("message") or "").strip()
    if not message:
        return JsonResponse({"error": "Missing 'message'"}, status=400)

    thread_id = (payload.get("thread_id") or request.headers.get("X-Thread-Id") or "default").strip()
    if not thread_id:
        thread_id = "default"

    try:
        result = get_app().invoke(
            {
                "messages": [
                    SystemMessage(content=DEFAULT_SYSTEM_PROMPT, id="system-prompt"),
                    HumanMessage(content=message),
                ]
            },
            config={"configurable": {"thread_id": thread_id}},
        )
    except (RuntimeError, ValueError) as exc:
        return JsonResponse({"error": str(exc)}, status=400)

    messages = result.get("messages") or []
    reply = next(
        (str(item.content) for item in reversed(messages) if isinstance(item, AIMessage)),
        "",
    )

    close_app()

    return JsonResponse(
        {
            "thread_id": thread_id,
            "reply": reply,
            "waiting_approval": bool(result.get("waiting_approval", False)),
            "products_from_db": result.get("products_from_db", []),
            "messages": [
                {
                    "role": "system" if isinstance(item, SystemMessage)
                    else "user" if isinstance(item, HumanMessage)
                    else "assistant" if isinstance(item, AIMessage)
                    else "unknown",
                    "content": item.content,
                }
                for item in messages
            ],
        },
        json_dumps_params={"ensure_ascii": False},
    )
