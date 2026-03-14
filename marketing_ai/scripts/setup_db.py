"""
Script: inizializza il database eseguendo le migrations.
Uso: python scripts/setup_db.py
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from marketing_ai.config.settings import settings
import asyncpg


async def setup_db():
    print("Connessione al database...")
    conn = await asyncpg.connect(settings.DATABASE_URL)

    migrations_dir = Path(__file__).parent.parent / "database" / "migrations"
    migration_files = sorted(migrations_dir.glob("*.sql"))

    for migration_file in migration_files:
        print(f"Eseguendo migration: {migration_file.name}")
        sql = migration_file.read_text()
        await conn.execute(sql)
        print(f"  ✓ {migration_file.name}")

    # Seed opzionale
    seeds_dir = Path(__file__).parent.parent / "database" / "seeds"
    for seed_file in sorted(seeds_dir.glob("*.sql")):
        print(f"Eseguendo seed: {seed_file.name}")
        sql = seed_file.read_text()
        try:
            await conn.execute(sql)
            print(f"  ✓ {seed_file.name}")
        except Exception as e:
            print(f"  ! {seed_file.name}: {e} (ignorato)")

    await conn.close()
    print("\nDatabase inizializzato correttamente.")


if __name__ == "__main__":
    asyncio.run(setup_db())
