import asyncio
from prisma import Prisma

async def main():
    db = Prisma()
    await db.connect()
    missions = await db.mission.find_many(order={"createdAt": "desc"}, take=3)
    for m in missions:
        print(f"Mission: {m.id} | Status: {m.status}")
    await db.disconnect()

asyncio.run(main())
