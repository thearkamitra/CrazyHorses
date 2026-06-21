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

import os
import uuid

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from naive_eval import (
    MIN_SCORE,
    TOP_K,
    TAGS,
    _top_tags,
    chunk_text,
    cosine_matrix,
    embed_all,
    embedding_text,
    get_embedder,
    l2norm,
    users,
)

TAGS_COLLECTION = "tags"
USERS_COLLECTION = "users"

# Stable namespace so the same tag/user always maps to the same point id.
_POINT_NS = uuid.UUID("6f9619ff-8b86-d011-b42d-00c04fc964ff")


def _point_id(key: str) -> str:
    return str(uuid.uuid5(_POINT_NS, key))


def get_qdrant_client() -> QdrantClient:
    url = os.getenv("QDRANT_URL")
    if url:
        return QdrantClient(url=url, api_key=os.getenv("QDRANT_API_KEY"))
    path = os.getenv("QDRANT_PATH")
    if path:
        return QdrantClient(path=path)
    return QdrantClient(location=":memory:")


def _reset_collection(client: QdrantClient, name: str, dim: int) -> None:
    if client.collection_exists(name):
        client.delete_collection(name)
    client.create_collection(
        collection_name=name,
        vectors_config=VectorParams(size=dim, distance=Distance.COSINE),
    )


def index_tags(client: QdrantClient, embed):
    """Embed every tag label and store it in the `tags` collection."""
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
    return vecs


def index_users(client: QdrantClient, embed, tag_vecs) -> None:
    """Embed every user and store it in the `users` collection.

    The user's top tags (same computation as naive_eval.score_users) are kept as
    payload so the tag-space match stays explainable and server-side only.
    """
    user_texts = [f"{u.name}. {u.description}" for u in users]
    user_vecs = l2norm(embed_all(embed, user_texts))
    sims = cosine_matrix(user_vecs, tag_vecs)  # (U, T) cosine
    _reset_collection(client, USERS_COLLECTION, user_vecs.shape[1])
    points = [
        PointStruct(
            id=_point_id(u.name),
            vector=user_vecs[ui].tolist(),
            payload={
                "name": u.name,
                "description": u.description,
                "top_tags": _top_tags(sims[ui]),
            },
        )
        for ui, u in enumerate(users)
    ]
    client.upsert(collection_name=USERS_COLLECTION, points=points)


def build_index(client: QdrantClient | None = None) -> QdrantClient:
    """Embed tags + users once and persist both collections to Qdrant."""
    client = client or get_qdrant_client()
    embed = get_embedder()
    tag_vecs = index_tags(client, embed)
    index_users(client, embed, tag_vecs)
    return client


def news_tags(
    client: QdrantClient,
    text: str,
    embed=None,
    top_k: int = TOP_K,
    min_score: float = MIN_SCORE,
) -> dict[str, float]:
    """Top tags for a (possibly long) news string via Qdrant tag search.

    Mirrors naive_eval.score_news: chunk the text, keep the BEST chunk
    similarity per tag, then return the strongest tags.
    """
    embed = embed or get_embedder()
    chunks = [c for c in chunk_text(text) if c.strip()]
    if not chunks:
        return {}
    vecs = l2norm(embed_all(embed, chunks))
    best: dict[str, float] = {}
    for vec in vecs:
        hits = client.query_points(
            collection_name=TAGS_COLLECTION,
            query=vec.tolist(),
            limit=top_k * 2,
        ).points
        for hit in hits:
            tag_id = hit.payload["tag_id"]
            score = float(hit.score)
            if score > best.get(tag_id, -1.0):
                best[tag_id] = score
    ranked = sorted(best.items(), key=lambda kv: -kv[1])[:top_k]
    return {tag_id: round(score, 4) for tag_id, score in ranked if score >= min_score}


def nearest_users(
    client: QdrantClient,
    text: str,
    embed=None,
    top_k: int = 5,
) -> list[tuple[str, float, dict]]:
    """Rank users by direct vector similarity to the news (Qdrant user search).

    The news is chunked and, per user, we keep the best chunk similarity (max),
    matching how naive_eval avoids diluting a topic across a long article.
    """
    embed = embed or get_embedder()
    chunks = [c for c in chunk_text(text) if c.strip()]
    if not chunks:
        return []
    vecs = l2norm(embed_all(embed, chunks))
    best: dict[str, tuple[float, dict]] = {}
    for vec in vecs:
        hits = client.query_points(
            collection_name=USERS_COLLECTION,
            query=vec.tolist(),
            limit=len(users),
        ).points
        for hit in hits:
            name = hit.payload["name"]
            score = float(hit.score)
            if score > best.get(name, (-2.0, {}))[0]:
                best[name] = (score, hit.payload)
    ranked = sorted(best.items(), key=lambda kv: -kv[1][0])[:top_k]
    return [(name, round(score, 4), payload) for name, (score, payload) in ranked]


def match_news_to_users(
    client: QdrantClient,
    text: str,
    embed=None,
    min_match: float = 0.0,
) -> list[tuple[str, float, list[str]]]:
    """Reproduce naive_eval.match_news_to_users on Qdrant-stored data.

    Interest = dot product of the two sparse tag vectors over their shared tags.
    Returns (user_name, match_score, shared_tags) sorted high to low.
    """
    ntags = news_tags(client, text, embed)
    records, _ = client.scroll(
        collection_name=USERS_COLLECTION,
        limit=10000,
        with_payload=True,
        with_vectors=False,
    )
    ranked: list[tuple[str, float, list[str]]] = []
    for record in records:
        utags = record.payload.get("top_tags", {})
        shared = ntags.keys() & utags.keys()
        score = sum(ntags[t] * utags[t] for t in shared)
        if score > min_match:
            ranked.append((record.payload["name"], round(score, 4), sorted(shared)))
    ranked.sort(key=lambda x: -x[1])
    return ranked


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
