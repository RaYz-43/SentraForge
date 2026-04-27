import asyncio

from infrastructure.messaging.worker import redis_stream_worker


async def _run() -> None:
    stop_event = asyncio.Event()
    await redis_stream_worker(stop_event)


def main() -> None:
    asyncio.run(_run())


if __name__ == "__main__":
    main()
