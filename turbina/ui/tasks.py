"""Execução em segundo plano. Operações rodam em fila (uma por vez); consultas em paralelo."""

from __future__ import annotations

import threading
import traceback
from collections.abc import Callable

from PySide6.QtCore import QObject, QRunnable, Qt, QThreadPool, Signal, Slot


class _Relay(QObject):
    """Vive na thread da interface e entrega os callbacks nela."""

    logged = Signal(str)
    finished = Signal(object, object)

    def __init__(self, on_log: Callable, on_done: Callable, parent: QObject):
        super().__init__(parent)
        self._on_log, self._on_done = on_log, on_done
        self.logged.connect(self._log, Qt.ConnectionType.QueuedConnection)
        self.finished.connect(self._finish, Qt.ConnectionType.QueuedConnection)

    @Slot(str)
    def _log(self, line: str) -> None:
        self._on_log(line)

    @Slot(object, object)
    def _finish(self, result, error) -> None:
        self.deleteLater()
        self._on_done(result, error)


def _emit(signal, *values) -> None:
    try:
        signal.emit(*values)
    except RuntimeError:
        pass  # janela já fechada: a operação continua mesmo assim


def _execute(work: Callable, relay: _Relay) -> None:
    try:
        result, error = work(lambda line: _emit(relay.logged, line)), None
    except Exception as exc:  # a interface precisa saber de qualquer falha
        traceback.print_exc()
        result, error = None, exc
    _emit(relay.finished, result, error)


class _Job(QRunnable):
    def __init__(self, work: Callable, relay: _Relay):
        super().__init__()
        self.work, self.relay = work, relay

    def run(self) -> None:
        _execute(self.work, self.relay)


class TaskRunner(QObject):
    log = Signal(str)
    busy_changed = Signal(int, str)  # operações na fila, título da atual

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self._operations = QThreadPool(self)
        self._operations.setMaxThreadCount(1)
        self._titles: list[str] = []

    @property
    def busy(self) -> bool:
        return bool(self._titles)

    def run(self, title: str, work: Callable, on_done: Callable | None = None) -> None:
        """`work(log)` roda em segundo plano; `on_done(resultado)` na interface."""
        def done(result, error):
            self._titles.remove(title)
            self.log.emit(f"✖ {title}: {error}" if error else f"■ Finalizado: {title}")
            self.busy_changed.emit(len(self._titles), self._titles[0] if self._titles else "")
            if on_done:
                on_done(result)

        self._titles.append(title)
        self.busy_changed.emit(len(self._titles), self._titles[0])
        self._operations.start(_Job(work, _Relay(self.log.emit, done, self)))

    def query(self, work: Callable, on_done: Callable) -> None:
        """Consulta silenciosa (somente leitura): `work()` → `on_done(resultado)`."""
        def done(result, error):
            if error:
                self.log.emit(f"✖ Falha ao consultar: {error}")
            else:
                on_done(result)

        # Thread daemon: uma consulta lenta não impede o programa de fechar.
        relay = _Relay(self.log.emit, done, self)
        threading.Thread(target=_execute, args=(lambda _log: work(), relay), daemon=True).start()

    def wait_operations(self) -> None:
        self._operations.waitForDone(-1)
