import tempfile
from pathlib import Path

import chromadb
import streamlit as st

from app.agent import build_workflow
from app.kb_assistant import build_kb_assistant
from kb.embedder import HashEmbedder
from kb.indexer import index_vault
from kb.store import KnowledgeStore
from kb.tools import KnowledgeTools
from tests.fixtures import APPROVE, ERROR_REVIEW, GOOD_SPEC, SEC_REVIEW
from tests.scripted import ScriptedLlm, ToolCallingLlm
from workbench.service import WorkbenchService
from workbench.storage import HistoryStore

ROOT = Path(__file__).resolve().parents[1]


@st.cache_resource
def demo_service() -> WorkbenchService:
    tmp = Path(tempfile.mkdtemp())
    vault = tmp / "kb-vault"
    vault.mkdir(parents=True, exist_ok=True)
    (vault / "REST API.md").write_text(
        "---\ntags: [api, rest]\n---\n"
        "# REST API\n\n"
        "## Коди станів\n"
        "200 OK — успіх, 201 Created — створено, 400 Bad Request — помилка валідації, 409 Conflict — конфлікт.\n\n"
        "## Автентифікація\n"
        "Для захищених ендпоінтів використовуйте заголовок Authorization: Bearer <token>.\n",
        encoding="utf-8",
    )
    store = KnowledgeStore(
        HashEmbedder(),
        "demo_kb",
        client=chromadb.PersistentClient(path=str(tmp / "chroma")),
    )
    index_vault(vault, store)
    tools = KnowledgeTools(store, vault, top_k=3, max_distance=0.9)
    team = ScriptedLlm(
        model="demo",
        script={
            "rest api architect": [GOOD_SPEC],
            "error-handling specialist": [ERROR_REVIEW],
            "api security engineer": [SEC_REVIEW],
            "lead api reviewer": [APPROVE],
        },
    )

    class DemoKb(ToolCallingLlm):
        async def generate_content_async(self, llm_request, stream=False):
            if not self.calls and not llm_request.contents[-1].parts[0].function_response:
                self.calls = [("search_knowledge", {"query": "коди станів REST API"})]
            async for r in super().generate_content_async(llm_request, stream):
                yield r

    kb_model = DemoKb(
        model="demo",
        answer=(
            "Для створення ресурсу використовуйте код 201 Created, "
            "а для конфлікту стану — 409 Conflict [[REST API#Коди станів]]."
        ),
    )
    return WorkbenchService(
        build_workflow(team, kb_search=tools.search_knowledge),
        build_kb_assistant(kb_model, tools),
        HistoryStore(tmp / "history.db"),
        vault,
        "kb-vault",
    )


st.session_state.setdefault("service", demo_service())
exec((ROOT / "streamlit_app.py").read_text(encoding="utf-8"))