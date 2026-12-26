"""Worker xử lý nặng trong luồng nền; không cập nhật Tkinter trực tiếp."""

from concurrent.futures import ThreadPoolExecutor
from queue import Queue
from threading import Lock
from typing import Callable


class ImageAnalysisWorker:
    """Giữ một executor duy nhất và bắt callback về luồng Tkinter bằng polling."""

    def __init__(self, max_workers: int = 2) -> None:
        self._executor = ThreadPoolExecutor(
            max_workers=max_workers,
            thread_name_prefix="flowchart-worker",
        )
        self._lock = Lock()
        self._running = False
        self._completion_queue: Queue = Queue()

    def is_running(self) -> bool:
        with self._lock:
            return self._running

    def submit(
        self,
        task: Callable,
        on_done: Callable[[object], None] | None = None,
        on_error: Callable[[Exception], None] | None = None,
    ) -> None:
        with self._lock:
            if self._running:
                raise RuntimeError("Đang có tác vụ xử lý; hãy đợi tác vụ hoàn tất.")
            self._running = True

        future = self._executor.submit(task)

        def _complete() -> None:
            try:
                result = future.result()
                self._completion_queue.put(("success", result, on_done))
            except Exception as error:
                self._completion_queue.put(("error", error, on_error))
            finally:
                with self._lock:
                    self._running = False
        future.add_done_callback(lambda _future: _complete())

    def poll_completion(self) -> bool:
        """Trả completion về caller; caller phải gọi callback trong luồng Tkinter."""
        if self._completion_queue.empty():
            return False
        status, payload, callback = self._completion_queue.get_nowait()
        if callback is not None:
            callback(payload)
        return True

    def shutdown(self) -> None:
        self._executor.shutdown(wait=False, cancel_futures=True)
