from workbench.storage import HistoryStore


def test_storage_add_rate_summary(tmp_path):
    store = HistoryStore(tmp_path / "test.db")
    r1 = store.add("ask", "Q1", "A1", llm_calls=1, tokens=100, seconds=1.5)
    r2 = store.add("team", "Q2", "A2", llm_calls=4, tokens=500, seconds=4.5, stop_reason="approved")
    store.rate(r1, 1)
    store.rate(r2, 0)
    store.mark_saved(r2, "/vault/Inbox/spec.md")

    summary = store.summary()
    assert summary["runs"] == 2
    assert summary["tokens"] == 600
    assert summary["positive_share"] == 0.5
    assert summary["saved"] == 1


def test_storage_list_limit(tmp_path):
    store = HistoryStore(tmp_path / "test.db")
    for i in range(5):
        store.add("ask", f"Q{i}", f"A{i}", 1, 10, 0.5)
    assert len(store.list(limit=3)) == 3