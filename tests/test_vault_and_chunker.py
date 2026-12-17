import pytest

from kb.chunker import chunk_note
from kb.vault import iter_notes, resolve_note_path


def test_parse_note_properties_and_links(vault):
    notes = list(iter_notes(vault))
    assert len(notes) == 6
    assert any(n.tags for n in notes)
    assert all("source" in n.properties for n in notes)
    assert any(len(n.links) >= 1 for n in notes)


def test_resolve_note_path_blocks_traversal(vault):
    with pytest.raises(ValueError):
        resolve_note_path(vault, "../../etc/passwd")
    with pytest.raises(ValueError):
        resolve_note_path(vault, "/etc/hosts")


def test_chunk_note_splits_by_headings(vault):
    note = next(iter_notes(vault))
    chunks = chunk_note(note, max_chars=1200)
    assert len(chunks) >= 2
    assert all(c.id.startswith(note.path + "::") for c in chunks)
    assert all(note.title in c.embed_text for c in chunks)