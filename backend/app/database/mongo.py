from copy import deepcopy
from datetime import datetime, timezone
from typing import Any

from motor.motor_asyncio import AsyncIOMotorClient

from app.core.config import settings


class Database:
    def __init__(self):
        self.client: AsyncIOMotorClient | None = None
        self.mongo = None
        self.memory: dict[str, list[dict[str, Any]]] = {}

    async def connect(self):
        self.client = AsyncIOMotorClient(settings.mongodb_uri, serverSelectionTimeoutMS=1500)
        self.mongo = self.client[settings.mongodb_db]
        try:
            await self.client.admin.command("ping")
            print("MongoDB connected")
        except Exception:
            self.mongo = None
            print("MongoDB unavailable; using process-local development storage")

    async def close(self):
        if self.client:
            self.client.close()

    async def insert_one(self, collection: str, document: dict[str, Any]) -> str:
        document = deepcopy(document)
        if self.mongo is not None:
            result = await self.mongo[collection].insert_one(document)
            return str(result.inserted_id)
        document["_id"] = document.get("_id") or datetime.now(timezone.utc).isoformat()
        self.memory.setdefault(collection, []).append(document)
        return str(document["_id"])

    async def replace_one(self, collection: str, query: dict[str, Any], document: dict[str, Any]) -> str:
        replacement = deepcopy(document)
        if self.mongo is not None:
            await self.mongo[collection].replace_one(query, replacement, upsert=True)
            return str(replacement.get("_id", query.get("_id", "")))

        records = self.memory.setdefault(collection, [])
        for index, record in enumerate(records):
            if all(record.get(key) == value for key, value in query.items()):
                replacement.setdefault("_id", record.get("_id"))
                records[index] = replacement
                return str(replacement["_id"])
        replacement.setdefault("_id", query.get("_id") or datetime.now(timezone.utc).isoformat())
        records.append(replacement)
        return str(replacement["_id"])

    async def find_one(self, collection: str, query: dict[str, Any]) -> dict[str, Any] | None:
        if self.mongo is not None:
            result = await self.mongo[collection].find_one(query)
            return result
        for document in self.memory.setdefault(collection, []):
            if all(document.get(key) == value for key, value in query.items()):
                return deepcopy(document)
        return None

    async def find_many(self, collection: str, query: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        query = query or {}
        if self.mongo is not None:
            cursor = self.mongo[collection].find(query)
            return [document async for document in cursor]
        return [
            deepcopy(document)
            for document in self.memory.setdefault(collection, [])
            if all(document.get(key) == value for key, value in query.items())
        ]

    async def count(self, collection: str, query: dict[str, Any] | None = None) -> int:
        query = query or {}
        if self.mongo is not None:
            return await self.mongo[collection].count_documents(query)
        return len(await self.find_many(collection, query))


db = Database()
