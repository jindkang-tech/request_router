import os
import asyncpg
import json
import logging

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://router_user:router_password@localhost:5432/router_db")

pool: asyncpg.Pool = None
logger = logging.getLogger(__name__)

async def init_db():
    global pool
    try:
        pool = await asyncpg.create_pool(DATABASE_URL)
        # Initialize schema if missing
        async with pool.acquire() as conn:
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS requests_log (
                    id SERIAL PRIMARY KEY,
                    client_id VARCHAR(255) NOT NULL,
                    destination VARCHAR(512) NOT NULL,
                    payload JSONB NOT NULL,
                    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
                );
            """)
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")

async def log_request(client_id: str, destination: str, payload: dict):
    if pool is None:
        logger.warning("Database pool not initialized, skipping log")
        return
    
    try:
        async with pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO requests_log (client_id, destination, payload)
                VALUES ($1, $2, $3)
                """,
                client_id,
                destination,
                json.dumps(payload)
            )
    except Exception as e:
        logger.error(f"Failed to securely log request to DB: {e}")

async def close_db():
    if pool:
        await pool.close()
