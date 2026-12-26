import chromadb
import pytest

from kb.embedder import HashEmbedder
from kb.indexer import index_vault
from kb.store import EmbedderMismatch, KnowledgeStore
from kb.vault import iter_notes


def test_index_then_search(vault, store):
    report = index_vault(vault, store)
    assert report.added == 6 and store.count() == report.chunks
    target = next(iter_notes(vault))
    hits = store.search(target.title, k=3)
    assert hits and any(h.path == target.path for h in hits)


def test_incremental_reindex(vault, store):
    index_vault(vault, store)
    assert index_vault(vault, store).unchanged == 6
    notes = list(iter_notes(vault))
    first_file = vault / notes[0].path
    second_file = vault / notes[1].path
    first_file.write_text(first_file.read_text(encoding="utf-8") + "\nДодатковий рядок.\n", encoding="utf-8")
    second_file.unlink()
    report = index_vault(vault, store)
    assert (report.updated, report.deleted, report.unchanged) == (1, 1, 4)
    assert notes[1].path not in store.indexed_hashes()


def test_tag_filter(vault, store):
    index_vault(vault, store)
    tagged_note = next(n for n in iter_notes(vault) if n.tags)
    tag = tagged_note.tags[0]
    hits = store.search(tagged_note.title, k=5, tag=tag)
    assert hits


def test_embedder_mismatch_is_detected(tmp_path):
    client = chromadb.PersistentClient(path=str(tmp_path / "db"))
    KnowledgeStore(HashEmbedder(dim=256), "kb_one", client=client)
    with pytest.raises(EmbedderMismatch):
        KnowledgeStore(HashEmbedder(dim=128), "kb_one", client=client)