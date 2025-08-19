"""MongoDB Connection Module
This module provides functionality to connect to MongoDB database.
"""
import asyncio
import os
from typing import Optional

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo.errors import ConnectionFailure


class Mongo:
    def __init__(self, database: str):
        self._client: Optional[AsyncIOMotorClient] = None
        self._db: Optional[AsyncIOMotorDatabase] = None

        # configuration
        self.MONGODB_URI = os.environ.get("MONGODB_URI", "mongodb://mongodb:27017")
        self.DATABASE_NAME = database

    async def connect_to_mongodb(self) -> AsyncIOMotorDatabase:
        """Connect to MongoDB and return database instance
        Returns:
            AsyncIOMotorDatabase: MongoDB database instance
        """

        if self._db is not None:
            return self._db

        try:
            _client = AsyncIOMotorClient(self.MONGODB_URI)
            # Ping the server to confirm connection
            await _client.admin.command('ping')
            print("Successfully connected to MongoDB")

            self._db = _client[self.DATABASE_NAME]
            return self._db
        except ConnectionFailure as e:
            print(f"Failed to connect to MongoDB: {e}")
            raise

    async def get_database(self) -> AsyncIOMotorDatabase:
        """Get MongoDB database instance
        Returns:
            AsyncIOMotorDatabase: MongoDB database instance
        """
        if self._db is None:
            return await self.connect_to_mongodb()
        return self._db

    async def close_mongodb_connection(self):
        """Close MongoDB connection"""
        if self._client is not None:
            self._client.close()
            print("MongoDB connection closed")


async def test():
    mongo = Mongo(database="test")
    db = await mongo.connect_to_mongodb()  # Await connection
    collections = await db.list_collection_names()  # Await async method
    print("Collections:", collections)

    await mongo.close_mongodb_connection()  # Await close for clean exit


if __name__ == "__main__":
    asyncio.run(test())
