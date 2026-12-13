"""Role -> chat model, and the one place a model is called."""

import os

from langchain.chat_models import init_chat_model

KEYS = {"google_genai": ("GOOGLE_API_KEY", "GEMINI_API_KEY"), "groq": ("GROQ_API_KEY",)}


def missing_keys(models: dict) -> list[str]:
    providers = {spec["provider"] for spec in models.values()}
    return [KEYS[p][-1] for p in sorted(providers) if p in KEYS and not any(map(os.getenv, KEYS[p]))]


def chat(spec: dict):
    options = {k: v for k, v in spec.items() if k not in ("provider", "model")}
    return init_chat_model(
        spec["model"], model_provider=spec["provider"], max_retries=6, timeout=90, **options
    )


def ask(context, role: str, schema, system: str, user: str, stub):
    """One structured call. The reply matches `schema` or the call is retried.
    Offline runs call the agent's deterministic `stub` instead."""
    if context.offline:
        return stub()
    model = chat(context.settings.models[role]).with_structured_output(schema, method="json_schema")
    return model.with_retry(stop_after_attempt=3).invoke(
        [("system", system), ("human", user)],
        config={"run_name": role, "tags": [f"role:{role}"]},
    )
