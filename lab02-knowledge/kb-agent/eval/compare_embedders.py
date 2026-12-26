"""Порівняння моделей ембедингів на eval/retrieval_set.json.

Запуск: uv run python -m eval.compare_embedders
"""

import json
import time
from pathlib import Path

import chromadb

from eval.eval_retrieval import SET_PATH, evaluate
from kb.config import load_config
from kb.embedder import GeminiEmbedder, LocalEmbedder
from kb.indexer import index_vault
from kb.store import KnowledgeStore


def run_benchmark(label: str, embedder, collection_name: str, cfg, cases: list[dict], k: int = 4) -> dict:
    db_path = Path("chroma_compare")
    db_path.mkdir(exist_ok=True)
    client = chromadb.PersistentClient(path=str(db_path))

    # Перестворюємо колекцію, щоб заміри були чесними
    try:
        client.delete_collection(collection_name)
    except Exception:
        pass

    store = KnowledgeStore(embedder, collection_name, client=client)

    t0 = time.perf_counter()
    report_idx = index_vault(cfg.vault_path, store, cfg.chunk_chars)
    idx_time = round(time.perf_counter() - t0, 2)

    ev = evaluate(store, cases, k=k, max_distance=cfg.max_distance)
    in_dists = [r["best_distance"] for r in ev["rows"] if r["expected"] and r["best_distance"] is not None]
    out_dists = [r["best_distance"] for r in ev["rows"] if not r["expected"] and r["best_distance"] is not None]

    return {
        "model": label,
        "chunks": report_idx.chunks,
        "idx_time_s": idx_time,
        "hit_at_4": ev["hit_at_k"],
        "mrr": ev["mrr"],
        "max_in_scope": max(in_dists) if in_dists else None,
        "min_out_of_scope": min(out_dists) if out_dists else None,
        "gap": round(min(out_dists) - max(in_dists), 3) if (in_dists and out_dists) else None,
    }


def main() -> None:
    cfg = load_config()
    cases = json.loads(SET_PATH.read_text(encoding="utf-8"))
    results = []

    models = [
        ("all-MiniLM-L6-v2", LocalEmbedder("sentence-transformers/all-MiniLM-L6-v2"), "cmp_minilm"),
        ("gemini-embedding-001", GeminiEmbedder("gemini-embedding-001", cfg.embed_dim), "cmp_gemini_001"),
        ("gemini-embedding-2", GeminiEmbedder("gemini-embedding-2-preview", cfg.embed_dim), "cmp_gemini_2"),
    ]

    for label, embedder, col_name in models:
        print(f"\n--- Тестую {label} ---")
        try:
            res = run_benchmark(label, embedder, col_name, cfg, cases)
            results.append(res)
            print(res)
        except Exception as exc:
            print(f"ПОМИЛКА для {label}: {exc}")

    out_path = Path("eval/embedders_comparison.json")
    out_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nЗбережено у {out_path}")


if __name__ == "__main__":
    main()