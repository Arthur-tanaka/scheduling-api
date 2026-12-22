import pytest

from config.celery import app


@pytest.fixture(autouse=True)
def celery_eager():
    """Executa as tarefas do Celery na hora, sem precisar do Redis nos testes."""
    app.conf.task_always_eager = True
    yield
    app.conf.task_always_eager = False
