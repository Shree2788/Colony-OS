"""
Colony.OS — Async Prisma DB Session
Singleton pattern for the shared Prisma client.
"""
from prisma import Prisma

# Single shared async client instance
db_client = Prisma(auto_register=True)
