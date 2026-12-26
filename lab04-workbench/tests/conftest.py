from pathlib import Path

import chromadb
import pytest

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


@pytest.fixture
def vault(tmp_path) -> Path:
    target = tmp_path / "kb-vault"
    target.mkdir(parents=True, exist_ok=True)
    note = target / "REST API.md"
    note.write_text(
        "---\ntags: [api, rest]\n---\n"
        "# REST API\n\n"
        "## Методи\n"
        "Використовуйте GET для читання, POST для створення, PATCH для часткового оновлення.\n\n"
        "## Коди станів\n"
        "200 OK — успіх, 201 Created — створено, 400 Bad Request — помилка валідації, 409 Conflict — конфлікт.\n\n"
        "## Автентифікація\n"
        "Для захищених ендпоінтів використовуйте заголовок Authorization: Bearer <token>.\n",
        encoding="utf-8",
    )
    return target


@pytest.fixture
def kb_tools(vault, tmp_path) -> KnowledgeTools:
    store = KnowledgeStore(
        HashEmbedder(),
        "test_kb",
        client=chromadb.PersistentClient(path=str(tmp_path / "chroma")),
    )
    index_vault(vault, store)
    return KnowledgeTools(store, vault, top_k=3, max_distance=0.9)


@pytest.fixture
def service(kb_tools, vault, tmp_path) -> WorkbenchService:
    team_model = ScriptedLlm(
        model="scripted",
        script={
            "rest api architect": [GOOD_SPEC],
            "error-handling specialist": [ERROR_REVIEW],
            "api security engineer": [SEC_REVIEW],
            "lead api reviewer": [APPROVE],
        },
    )
    kb_model = ToolCallingLlm(
        model="scripted",
        calls=[("search_knowledge", {"query": "коди станів REST API"})],
        answer="Для створення ресурсу використовуйте 201 Created [[REST API#Коди станів]].",
    )
    return WorkbenchService(
        team_agent=build_workflow(team_model, kb_search=kb_tools.search_knowledge),
        kb_agent=build_kb_assistant(kb_model, kb_tools),
        history=HistoryStore(tmp_path / "history.db"),
        vault=vault,
        vault_name="kb-vault",
    )