import uuid

import structlog
from qdrant_client import AsyncQdrantClient
from qdrant_client.http import models

from app.core.config import settings
from app.infrastructure.vector.embeddings import HashEmbeddingProvider


logger = structlog.get_logger(__name__)


class VectorStore:
    def __init__(self) -> None:
        self.client = AsyncQdrantClient(url=settings.qdrant_url)
        self.collection = settings.qdrant_collection
        self.embeddings = HashEmbeddingProvider()

    async def ensure_collection(self) -> None:
        collections = await self.client.get_collections()
        existing_names = {collection.name for collection in collections.collections}
        if self.collection in existing_names:
            return
        await self.client.create_collection(
            collection_name=self.collection,
            vectors_config=models.VectorParams(
                size=self.embeddings.dimension,
                distance=models.Distance.COSINE,
            ),
        )

    async def upsert_email(
        self,
        *,
        organization_id: uuid.UUID,
        email_id: uuid.UUID,
        subject: str,
        sender: str,
        body: str,
        category: str,
    ) -> str | None:
        await self.ensure_collection()
        point_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f"{organization_id}:{email_id}"))
        vector = await self.embeddings.embed(f"{subject}\n{sender}\n{body}")
        await self.client.upsert(
            collection_name=self.collection,
            points=[
                models.PointStruct(
                    id=point_id,
                    vector=vector,
                    payload={
                        "organization_id": str(organization_id),
                        "email_id": str(email_id),
                        "subject": subject,
                        "sender": sender,
                        "snippet": body[:500],
                        "category": category,
                    },
                )
            ],
        )
        return point_id

    async def search_emails(
        self,
        *,
        organization_id: uuid.UUID,
        query: str,
        limit: int = 10,
    ) -> list[dict[str, object]]:
        await self.ensure_collection()
        vector = await self.embeddings.embed(query)
        hits = await self.client.search(
            collection_name=self.collection,
            query_vector=vector,
            query_filter=models.Filter(
                must=[
                    models.FieldCondition(
                        key="organization_id",
                        match=models.MatchValue(value=str(organization_id)),
                    )
                ]
            ),
            limit=limit,
        )
        results: list[dict[str, object]] = []
        for hit in hits:
            payload = hit.payload or {}
            results.append(
                {
                    "email_id": payload.get("email_id"),
                    "subject": payload.get("subject", ""),
                    "sender": payload.get("sender", ""),
                    "score": float(hit.score),
                    "snippet": payload.get("snippet", ""),
                }
            )
        return results
