"""Cola de trabajos en segundo plano (un worker) con eventos para streaming (SSE)."""

import threading
import time
import traceback
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any, Callable, Iterator

_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="chorus-job")
_jobs: dict[str, "Job"] = {}
_queue: list[str] = []
_qlock = threading.Lock()
MAX_JOBS = 50  # se olvidan los más viejos ya terminados


@dataclass
class Job:
    id: str
    name: str
    status: str = "pending"  # pending | running | done | error | cancelled
    result: Any = None
    error: str | None = None
    events: list[dict] = field(default_factory=list)
    cancelled: bool = False
    cond: threading.Condition = field(default_factory=threading.Condition)
    created: float = field(default_factory=time.time)

    def emit(self, ev: dict):
        with self.cond:
            self.events.append(ev)
            self.cond.notify_all()

    def position(self) -> int:
        with _qlock:
            return _queue.index(self.id) if self.id in _queue else -1

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "status": self.status,
            "result": self.result,
            "error": self.error,
            "queue_position": self.position(),
        }

    def stream(self, start: int = 0, timeout: float = 15.0) -> Iterator[tuple[int, dict | None]]:
        """Itera (índice, evento) desde `start`; emite (i, None) como keep-alive si no hay novedades."""
        i = start
        while True:
            with self.cond:
                if i >= len(self.events) and self.status in ("pending", "running"):
                    self.cond.wait(timeout)
                batch = self.events[i:]
                finished = self.status not in ("pending", "running")
            for ev in batch:
                yield i, ev
                i += 1
            if finished and i >= len(self.events):
                return
            if not batch:
                yield i, None


def submit(name: str, fn: Callable[[Job], Any], on_finish: Callable[[], None] | None = None) -> Job:
    """`fn(job)` puede llamar `job.emit(evento)` y debe devolver el resultado final."""
    job = Job(id=uuid.uuid4().hex[:12], name=name)
    _jobs[job.id] = job
    with _qlock:
        _queue.append(job.id)
    _gc()

    def run():
        with _qlock:
            if job.id in _queue:
                _queue.remove(job.id)
        try:
            if job.cancelled:
                job.status = "cancelled"
                return
            job.status = "running"
            job.emit({"type": "status", "status": "running"})
            job.result = fn(job)
            job.status = "cancelled" if job.cancelled else "done"
        except Exception as e:  # noqa: BLE001 — el error se muestra en la UI
            traceback.print_exc()
            job.error = str(e)
            job.status = "error"
            job.emit({"type": "error", "error": job.error})
        finally:
            with job.cond:
                job.cond.notify_all()
            if on_finish:
                on_finish()

    _executor.submit(run)
    return job


def busy() -> bool:
    """Hay algún trabajo en cola o en curso."""
    with _qlock:
        return any(j.status in ("pending", "running") for j in _jobs.values())


def get(job_id: str) -> Job | None:
    return _jobs.get(job_id)


def cancel(job_id: str) -> bool:
    job = _jobs.get(job_id)
    if not job or job.status not in ("pending", "running"):
        return False
    job.cancelled = True
    job.emit({"type": "cancelled"})
    return True


def _gc():
    done = [j for j in _jobs.values() if j.status not in ("pending", "running")]
    for j in sorted(done, key=lambda j: j.created)[: max(0, len(_jobs) - MAX_JOBS)]:
        _jobs.pop(j.id, None)
