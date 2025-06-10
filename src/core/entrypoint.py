import asyncio
import contextlib
import signal
import threading
import typing
from types import FrameType

from src.core.core_container import CoreContainer
from src.core.settings import Settings
from src.core.utils import asyncify, unwire_subcontainers, wire_subcontainers

HANDLED_SIGNALS = (
    signal.SIGINT,
    signal.SIGTERM,
)


class Entrypoint:
    def __init__(
        self,
        *,
        settings: Settings | None = None,
        container: CoreContainer | None = None,
    ):
        self._config = settings or Settings()
        self._container = container or CoreContainer()
        self._container.config.from_dict(
            {
                **self._config.model_dump(),
            }
        )
        self._signal_event = asyncio.Event()
        self._logger = self._container.logger()

    async def serve(self) -> None:
        with self.capture_signals():
            try:
                await self.startup()
                await self._signal_event.wait()
            finally:
                await self.shutdown()

    def run(self) -> None:
        asyncio.run(self.serve())

    async def startup(self) -> None:
        await asyncify(self._container.init_resources())
        wire_subcontainers(self._container)
        
        # Initialize ClickHouse
        try:
            clickhouse_init_service = self._container.clickhouse_init_service()
            await clickhouse_init_service.initialize_database()
        except Exception as e:
            self._logger.error(f"Failed to initialize ClickHouse: {e}")

    async def shutdown(self) -> None:
        await asyncify(self._container.shutdown_resources())
        unwire_subcontainers(self._container)

    @contextlib.contextmanager
    def capture_signals(self) -> typing.Generator[None, None, None]:
        # Copyright © 2017-present,
        # Signals can only be listened to from the main thread.
        if threading.current_thread() is not threading.main_thread():
            yield  # pragma: no cover
            return  # pragma: no cover
        # always use signal.signal, even if loop.add_signal_handler is available
        # this allows to restore previous signal handlers later on
        original_handlers = {
            sig: signal.signal(sig, self.handle_exit) for sig in HANDLED_SIGNALS
        }
        try:
            yield
        finally:
            for sig, handler in original_handlers.items():
                signal.signal(sig, handler)

    def handle_exit(self, sig: int, frame: FrameType | None = None) -> None:
        loop = asyncio.get_running_loop()
        if not self._signal_event.is_set():
            loop.call_soon_threadsafe(self._signal_event.set)


if __name__ == "__main__":
    Entrypoint().run()
