from fastapi import Request


def get_graph_repo(request: Request):
    return request.app.state.graph_repo


def get_groq_service(request: Request):
    return request.app.state.groq_service


def get_chat_llm_service(request: Request):
    """Return the dedicated fast chat LLM (e.g. Gemini) when configured, else primary LLM."""
    chat_llm = getattr(request.app.state, "chat_llm_service", None)
    if chat_llm is not None and getattr(chat_llm, "is_live", False):
        return chat_llm
    return request.app.state.groq_service


def get_settings(request: Request):
    return request.app.state.settings


def get_rel_store(request: Request):
    return getattr(request.app.state, "rel_store", None)
