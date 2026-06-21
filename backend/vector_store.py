"""Qdrant-backed mirror of naive_eval: tags + users embeddings + news search.

Two logically separate collections live in Qdrant:
  - tags  : one point per taxonomy tag (embedding of its `label`).
  - users : one point per user (embedding of "name. description") plus the
            user's top tags as payload, computed exactly like naive_eval.

The embedder, taxonomy, scoring and chunking are reused from naive_eval so the
numbers match that prototype; only the storage and nearest-neighbour search
move into Qdrant. Given a news string you can:
  - nearest_users(): rank users by direct vector similarity (Qdrant search);
  - match_news_to_users(): reproduce naive_eval's explainable tag-space match.

Connection (env, in priority order):
  QDRANT_URL [+ QDRANT_API_KEY]  -> remote/standalone Qdrant server
  QDRANT_PATH                    -> local on-disk Qdrant (no server needed)
  (neither set)                  -> in-memory Qdrant (ephemeral)
"""
from __future__ import annotations

import atexit
import os
import uuid

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchValue,
    PointStruct,
    VectorParams,
)

from naive_eval import (
    MIN_SCORE,
    TOP_K,
    TAGS,
    chunk_text,
    embed_all,
    embedding_text,
    get_embedder,
    l2norm,
    users,
)

TAGS_COLLECTION = "tags"
USERS_COLLECTION = "users"
POSITIONS_COLLECTION = "positions"
DOCUMENTS_COLLECTION = "documents"

# Scope marker for documents shared across all clients (CIO list, news feed).
GLOBAL_DOC_SCOPE = "*"

# Stable namespace so the same tag/user always maps to the same point id.
_POINT_NS = uuid.UUID("6f9619ff-8b86-d011-b42d-00c04fc964ff")

_CLIENT: QdrantClient | None = None


def _point_id(key: str) -> str:
    return str(uuid.uuid5(_POINT_NS, key))


def get_qdrant_client() -> QdrantClient:
    """Process-wide singleton client (avoids re-locking the local on-disk store)."""
    global _CLIENT
    if _CLIENT is not None:
        return _CLIENT
    url = os.getenv("QDRANT_URL")
    if url:
        _CLIENT = QdrantClient(url=url, api_key=os.getenv("QDRANT_API_KEY"))
    elif os.getenv("QDRANT_PATH"):
        _CLIENT = QdrantClient(path=os.getenv("QDRANT_PATH"))
    else:
        _CLIENT = QdrantClient(location=":memory:")
    return _CLIENT


@atexit.register
def _close_client() -> None:
    """Close the local store cleanly so it doesn't error during interpreter shutdown."""
    global _CLIENT
    if _CLIENT is not None:
        try:
            _CLIENT.close()
        except Exception:
            pass
        _CLIENT = None


def _reset_collection(client: QdrantClient, name: str, dim: int) -> None:
    if client.collection_exists(name):
        client.delete_collection(name)
    client.create_collection(
        collection_name=name,
        vectors_config=VectorParams(size=dim, distance=Distance.COSINE),
    )


def _ensure_collection(client: QdrantClient, name: str, dim: int) -> None:
    if not client.collection_exists(name):
        client.create_collection(
            collection_name=name,
            vectors_config=VectorParams(size=dim, distance=Distance.COSINE),
        )


def _tags_for_vector(
    client: QdrantClient, vec, top_k: int = TOP_K, min_score: float = MIN_SCORE
) -> dict[str, float]:
    """Top tags for a single (normalized) vector via Qdrant tag search."""
    hits = client.query_points(
        collection_name=TAGS_COLLECTION, query=vec.tolist(), limit=top_k
    ).points
    return {h.payload["tag_id"]: round(float(h.score), 4) for h in hits if h.score >= min_score}


def index_tags(client: QdrantClient | None = None, embed=None) -> None:
    """Embed every tag label and store it in the `tags` collection."""
    client = client or get_qdrant_client()
    embed = embed or get_embedder()
    texts = [embedding_text(t) for t in TAGS]
    vecs = l2norm(embed_all(embed, texts))
    _reset_collection(client, TAGS_COLLECTION, vecs.shape[1])
    points = [
        PointStruct(
            id=_point_id(tag.id),
            vector=vecs[i].tolist(),
            payload={"tag_id": tag.id, "label": tag.label, "category": tag.category},
        )
        for i, tag in enumerate(TAGS)
    ]
    client.upsert(collection_name=TAGS_COLLECTION, points=points)


def ensure_tags_indexed(client: QdrantClient | None = None, embed=None) -> None:
    """Index the tag taxonomy once; no-op if already fully present."""
    client = client or get_qdrant_client()
    if client.collection_exists(TAGS_COLLECTION) and client.count(TAGS_COLLECTION).count == len(TAGS):
        return
    index_tags(client, embed)


def upsert_user(
    client: QdrantClient | None,
    key: str,
    name: str,
    text: str,
    embed=None,
    top_k: int = TOP_K,
    min_score: float = MIN_SCORE,
) -> dict[str, float]:
    """Embed one user and store it in `users` with its top tags as payload.

    `key` is the stable identity (e.g. a client id); the tags are derived the
    same way as naive_eval.score_users, but the cosine top-k runs in Qdrant.
    """
    client = client or get_qdrant_client()
    embed = embed or get_embedder()
    vec = l2norm(embed_all(embed, [text]))[0]
    top_tags = _tags_for_vector(client, vec, top_k, min_score)
    _ensure_collection(client, USERS_COLLECTION, len(vec))
    client.upsert(
        collection_name=USERS_COLLECTION,
        points=[
            PointStruct(
                id=_point_id(key),
                vector=vec.tolist(),
                payload={"key": key, "name": name, "description": text, "top_tags": top_tags},
            )
        ],
    )
    return top_tags


def get_user_tags(client: QdrantClient | None, key: str) -> dict[str, float] | None:
    """Stored top tags for a user, or None if the user was never indexed."""
    client = client or get_qdrant_client()
    if not client.collection_exists(USERS_COLLECTION):
        return None
    records = client.retrieve(
        collection_name=USERS_COLLECTION, ids=[_point_id(key)], with_payload=True
    )
    return records[0].payload.get("top_tags", {}) if records else None


def index_users(client: QdrantClient | None = None, embed=None) -> None:
    """Embed naive_eval's demo users into the `users` collection (fresh)."""
    client = client or get_qdrant_client()
    embed = embed or get_embedder()
    if client.collection_exists(USERS_COLLECTION):
        client.delete_collection(USERS_COLLECTION)
    for user in users:
        upsert_user(client, user.name, user.name, f"{user.name}. {user.description}", embed)


def build_index(client: QdrantClient | None = None) -> QdrantClient:
    """Embed tags + demo users once and persist both collections to Qdrant."""
    client = client or get_qdrant_client()
    embed = get_embedder()
    index_tags(client, embed)
    index_users(client, embed)
    return client


def tag_overlap(
    news_tags_map: dict[str, float], user_tags_map: dict[str, float]
) -> tuple[float, list[str]]:
    """naive_eval's interest score: dot product of two sparse tag vectors."""
    shared = news_tags_map.keys() & user_tags_map.keys()
    score = sum(news_tags_map[t] * user_tags_map[t] for t in shared)
    return round(score, 4), sorted(shared)


def news_tags(
    client: QdrantClient | None,
    text: str,
    embed=None,
    top_k: int = TOP_K,
    min_score: float = MIN_SCORE,
) -> dict[str, float]:
    """Top tags for a (possibly long) news string via Qdrant tag search.

    Mirrors naive_eval.score_news: chunk the text, keep the BEST chunk
    similarity per tag, then return the strongest tags.
    """
    client = client or get_qdrant_client()
    embed = embed or get_embedder()
    chunks = [c for c in chunk_text(text) if c.strip()]
    if not chunks:
        return {}
    vecs = l2norm(embed_all(embed, chunks))
    best: dict[str, float] = {}
    for vec in vecs:
        hits = client.query_points(
            collection_name=TAGS_COLLECTION, query=vec.tolist(), limit=top_k * 2
        ).points
        for hit in hits:
            tag_id = hit.payload["tag_id"]
            score = float(hit.score)
            if score > best.get(tag_id, -1.0):
                best[tag_id] = score
    ranked = sorted(best.items(), key=lambda kv: -kv[1])[:top_k]
    return {tag_id: round(score, 4) for tag_id, score in ranked if score >= min_score}


def nearest_users(
    client: QdrantClient | None,
    text: str,
    embed=None,
    top_k: int = 5,
) -> list[tuple[str, float, dict]]:
    """Rank users by direct vector similarity to the news (Qdrant user search).

    The news is chunked and, per user, we keep the best chunk similarity (max),
    matching how naive_eval avoids diluting a topic across a long article.
    """
    client = client or get_qdrant_client()
    embed = embed or get_embedder()
    chunks = [c for c in chunk_text(text) if c.strip()]
    if not chunks:
        return []
    vecs = l2norm(embed_all(embed, chunks))
    best: dict[str, tuple[float, dict]] = {}
    for vec in vecs:
        hits = client.query_points(
            collection_name=USERS_COLLECTION, query=vec.tolist(), limit=len(users)
        ).points
        for hit in hits:
            name = hit.payload["name"]
            score = float(hit.score)
            if score > best.get(name, (-2.0, {}))[0]:
                best[name] = (score, hit.payload)
    ranked = sorted(best.items(), key=lambda kv: -kv[1][0])[:top_k]
    return [(name, round(score, 4), payload) for name, (score, payload) in ranked]


def _rank_users_by_tags(
    client: QdrantClient | None, text: str, embed=None, min_match: float = 0.0
) -> list[tuple[str, str, float, list[str]]]:
    """Shared core: rank stored users by tag overlap with a news string.

    Returns (key, name, score, shared_tags) sorted high to low.
    """
    client = client or get_qdrant_client()
    ntags = news_tags(client, text, embed)
    if not client.collection_exists(USERS_COLLECTION):
        return []
    records, _ = client.scroll(
        collection_name=USERS_COLLECTION, limit=10000, with_payload=True, with_vectors=False
    )
    ranked: list[tuple[str, str, float, list[str]]] = []
    for record in records:
        score, shared = tag_overlap(ntags, record.payload.get("top_tags", {}))
        if score > min_match:
            key = record.payload.get("key", record.payload.get("name"))
            ranked.append((key, record.payload.get("name", key), score, shared))
    ranked.sort(key=lambda x: -x[2])
    return ranked


def match_news_to_users(
    client: QdrantClient | None,
    text: str,
    embed=None,
    min_match: float = 0.0,
) -> list[tuple[str, float, list[str]]]:
    """Reproduce naive_eval.match_news_to_users on Qdrant-stored data.

    Interest = dot product of the two sparse tag vectors over their shared tags.
    Returns (user_name, match_score, shared_tags) sorted high to low.
    """
    return [(name, score, shared) for _, name, score, shared in _rank_users_by_tags(client, text, embed, min_match)]


def clients_for_news(
    client: QdrantClient | None,
    text: str,
    embed=None,
    min_match: float = 0.0,
) -> list[tuple[str, float, list[str]]]:
    """Like match_news_to_users but keyed by the stored identity (e.g. client id)."""
    return [(key, score, shared) for key, _, score, shared in _rank_users_by_tags(client, text, embed, min_match)]


def _client_filter(client_id: str) -> Filter:
    return Filter(must=[FieldCondition(key="client_id", match=MatchValue(value=client_id))])


def upsert_positions(client: QdrantClient | None, items: list[dict], embed=None) -> None:
    """Embed a client's portfolio positions into the `positions` collection.

    Each item: {"key", "client_id", "ticker", "name", "text"}. Used to map a
    news semantically onto the specific holdings it affects.
    """
    client = client or get_qdrant_client()
    embed = embed or get_embedder()
    items = [it for it in items if it.get("text")]
    if not items:
        return
    vecs = l2norm(embed_all(embed, [it["text"] for it in items]))
    created = not client.collection_exists(POSITIONS_COLLECTION)
    _ensure_collection(client, POSITIONS_COLLECTION, vecs.shape[1])
    if created and os.getenv("QDRANT_URL"):
        # Index client_id so per-client filtered search is fast on a real server
        # (local/in-memory Qdrant ignores payload indexes).
        try:
            client.create_payload_index(POSITIONS_COLLECTION, "client_id", "keyword")
        except Exception:
            pass
    points = [
        PointStruct(
            id=_point_id(it["key"]),
            vector=vecs[i].tolist(),
            payload={"client_id": it["client_id"], "ticker": it.get("ticker"), "name": it.get("name")},
        )
        for i, it in enumerate(items)
    ]
    client.upsert(collection_name=POSITIONS_COLLECTION, points=points)


def count_positions(client: QdrantClient | None, client_id: str) -> int:
    client = client or get_qdrant_client()
    if not client.collection_exists(POSITIONS_COLLECTION):
        return 0
    return client.count(POSITIONS_COLLECTION, count_filter=_client_filter(client_id)).count


def affected_positions(
    client: QdrantClient | None,
    client_id: str,
    text: str,
    embed=None,
    top_k: int = 5,
    min_score: float = 0.2,
) -> list[str]:
    """Return the client's holdings (ticker or name) most similar to the news."""
    client = client or get_qdrant_client()
    embed = embed or get_embedder()
    if not client.collection_exists(POSITIONS_COLLECTION):
        return []
    chunks = [c for c in chunk_text(text) if c.strip()]
    if not chunks:
        return []
    vecs = l2norm(embed_all(embed, chunks))
    best: dict[str, float] = {}
    for vec in vecs:
        hits = client.query_points(
            collection_name=POSITIONS_COLLECTION,
            query=vec.tolist(),
            query_filter=_client_filter(client_id),
            limit=top_k,
        ).points
        for hit in hits:
            score = float(hit.score)
            if score < min_score:
                continue
            asset = hit.payload.get("ticker") or hit.payload.get("name")
            if asset and score > best.get(asset, -1.0):
                best[asset] = score
    return [asset for asset, _ in sorted(best.items(), key=lambda kv: -kv[1])]


def count_documents(client: QdrantClient | None, scope: str) -> int:
    """Number of RAG documents stored for a scope (a client id or GLOBAL_DOC_SCOPE)."""
    client = client or get_qdrant_client()
    if not client.collection_exists(DOCUMENTS_COLLECTION):
        return 0
    return client.count(DOCUMENTS_COLLECTION, count_filter=_client_filter(scope)).count


def upsert_documents(client: QdrantClient | None, docs: list[dict], embed=None) -> None:
    """Embed free-text RAG documents into the `documents` collection.

    Each doc: {"key", "client_id" (or GLOBAL_DOC_SCOPE), "source", "content"}.
    """
    client = client or get_qdrant_client()
    embed = embed or get_embedder()
    docs = [d for d in docs if d.get("content")]
    if not docs:
        return
    vecs = l2norm(embed_all(embed, [d["content"] for d in docs]))
    created = not client.collection_exists(DOCUMENTS_COLLECTION)
    _ensure_collection(client, DOCUMENTS_COLLECTION, vecs.shape[1])
    if created and os.getenv("QDRANT_URL"):
        try:
            client.create_payload_index(DOCUMENTS_COLLECTION, "client_id", "keyword")
        except Exception:
            pass
    points = [
        PointStruct(
            id=_point_id(d["key"]),
            vector=vecs[i].tolist(),
            payload={"client_id": d["client_id"], "source": d.get("source", ""), "content": d["content"]},
        )
        for i, d in enumerate(docs)
    ]
    client.upsert(collection_name=DOCUMENTS_COLLECTION, points=points)


def retrieve_documents(
    client: QdrantClient | None,
    client_id: str,
    query: str,
    embed=None,
    top_k: int = 5,
) -> list[dict]:
    """Top-k RAG documents relevant to a query, scoped to the client + global docs."""
    client = client or get_qdrant_client()
    embed = embed or get_embedder()
    if not client.collection_exists(DOCUMENTS_COLLECTION) or not query.strip():
        return []
    vec = l2norm(embed_all(embed, [query]))[0]
    scope_filter = Filter(
        should=[
            FieldCondition(key="client_id", match=MatchValue(value=client_id)),
            FieldCondition(key="client_id", match=MatchValue(value=GLOBAL_DOC_SCOPE)),
        ]
    )
    hits = client.query_points(
        collection_name=DOCUMENTS_COLLECTION,
        query=vec.tolist(),
        query_filter=scope_filter,
        limit=top_k,
    ).points
    return [
        {"source": h.payload.get("source", ""), "content": h.payload.get("content", ""), "score": round(float(h.score), 4)}
        for h in hits
    ]


if __name__ == "__main__":
    client = build_index()
    print(f"indexed {len(TAGS)} tags and {len(users)} users into Qdrant\n")

    sample_news = (
        "Novo Nordisk shuts down its research division for a rare chronic "
        "disease, citing high costs and weak trial results. The decision ends "
        "a decade-long program and raises concerns among patient foundations "
        "that had partly funded the work."
    )
    print("NEWS:", sample_news[:70], "...\n")

    print("=== nearest users (direct vector search) ===")
    for name, score, _ in nearest_users(client, sample_news):
        print(f"  {score:6.3f}  {name}")
    print()

    print("=== who cares about this news (tag-space match) ===")
    for name, score, shared in match_news_to_users(client, sample_news):
        via = ", ".join(t.split(":", 1)[1] for t in shared) or "(no shared tags)"
        print(f"  {score:6.3f}  {name}")
        print(f"          via {via}")
