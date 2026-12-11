"""Tests for AI chat models, workflow graphs and runs."""

from __future__ import annotations

from types import SimpleNamespace
from typing import TYPE_CHECKING, Any, cast
from uuid import UUID, uuid4

import pytest
from langgraph.checkpoint.memory import MemorySaver

from cobalt.app.actions.run_workflow import RunWorkflowAction
from cobalt.app.ai import (
    LangChainChatModel,
    LangChainChatModelFactory,
    build_workflow_graph,
)
from cobalt.app.exceptions import InvalidModelError, WorkflowRunNotFoundError
from cobalt.app.http.controllers.workflow import WorkflowController
from cobalt.app.http.requests.run_workflow import RunWorkflowRequest
from cobalt.app.jobs import RunWorkflowJob
from cobalt.app.models.user import User
from cobalt.app.models.workflow_run import WorkflowRunRecord
from cobalt.app.providers.ai import AiServiceProvider, postgres_checkpoint_url
from cobalt.app.repositories.workflow_run import SqlWorkflowRunRepository
from cobalt.app.services.model_catalog import ModelCatalog
from cobalt.app.services.workflow import WorkflowService
from cobalt.config import Config
from tests.unit.fakes import RecordingJobDispatcher

if TYPE_CHECKING:
    from langchain_core.language_models.chat_models import BaseChatModel
    from sqlalchemy.ext.asyncio import AsyncSession

    from cobalt.app.contracts.workflow_run_repository import (
        WorkflowRunRepository,
    )


class FakeChatModel:
    """Chat model stub that echoes the prompt."""

    async def complete(self, prompt: str) -> str:
        """Return the prompt prefixed with ``echo:``."""
        return f"echo:{prompt}"


class FakeChatModelFactory:
    """Chat model factory stub that records requested models."""

    def __init__(self) -> None:
        """Start with no recorded models."""
        self.models: list[str | None] = []

    def create(self, model: str | None = None) -> FakeChatModel:
        """Record ``model`` and return the fake chat model."""
        self.models.append(model)
        return FakeChatModel()


class StubMessageModel:
    """Minimal LangChain stand-in returning a fixed message content."""

    def __init__(self, content: Any) -> None:
        """Store the content to return."""
        self._content = content

    async def ainvoke(self, prompt: str) -> Any:
        """Return a namespace carrying the stubbed content."""
        return SimpleNamespace(content=self._content)


def ai_config() -> Config:
    """Provide configuration with a test API key and one catalog model."""
    return Config(
        {
            "ai": {
                "checkpoint": "memory",
                "openai": {
                    "api_key": "test-key",
                    "base_url": "https://api.openai.com/v1",
                    "temperature": 0,
                },
            },
            "models": {
                "default": "gpt-4o-mini",
                "catalog": [
                    {"id": "gpt-4o-mini", "provider": "openai"},
                    {"id": "gpt-4o", "provider": "openai"},
                ],
            },
        },
    )


async def test_workflow_graph_runs_respond_node() -> None:
    """Compile and invoke the workflow graph with a fake chat model."""
    graph = build_workflow_graph(FakeChatModel(), MemorySaver())

    result = await graph.ainvoke(
        {"prompt": "hello", "response": ""},
        config={"configurable": {"thread_id": "test"}},
    )

    assert result["response"] == "echo:hello"


async def test_workflow_service_runs_and_passes_model(
    session: AsyncSession,
) -> None:
    """Run the graph through the service and persist the outcome."""
    factory = FakeChatModelFactory()
    runs = SqlWorkflowRunRepository(session)
    run_id = uuid4()
    await runs.add(
        WorkflowRunRecord(
            id=run_id,
            user_id=1,
            status="queued",
            model="gpt-4o",
            prompt="hello",
        ),
    )
    service = WorkflowService(cast("Any", factory), MemorySaver(), runs)

    response = await service.run(prompt="hello", model="gpt-4o", run_id=run_id)

    assert response == "echo:hello"
    assert factory.models == ["gpt-4o"]
    record = await runs.find(run_id)
    assert record is not None
    assert record.status == "completed"
    assert record.response == "echo:hello"


async def test_workflow_service_records_failures(
    session: AsyncSession,
) -> None:
    """Persist failures on the run record and re-raise them."""

    class FailingFactory:
        def create(self, model: str | None = None) -> FakeChatModel:
            raise RuntimeError("no key")

    runs = SqlWorkflowRunRepository(session)
    run_id = uuid4()
    await runs.add(
        WorkflowRunRecord(id=run_id, user_id=1, prompt="hello"),
    )
    service = WorkflowService(
        cast("Any", FailingFactory()),
        MemorySaver(),
        runs,
    )

    with pytest.raises(RuntimeError, match="no key"):
        await service.run(prompt="hello", run_id=run_id)

    record = await runs.find(run_id)
    assert record is not None
    assert record.status == "failed"
    assert record.error is not None
    assert "RuntimeError" in record.error


async def test_workflow_service_rejects_unknown_runs(
    session: AsyncSession,
) -> None:
    """Raise when the run record does not exist."""
    service = WorkflowService(
        cast("Any", FakeChatModelFactory()),
        MemorySaver(),
        SqlWorkflowRunRepository(session),
    )

    with pytest.raises(WorkflowRunNotFoundError):
        await service.run(prompt="hello", run_id=uuid4())


async def test_langchain_chat_model_returns_text_content() -> None:
    """Return string message content unchanged."""
    model = LangChainChatModel(
        cast("BaseChatModel", StubMessageModel("hello")),
    )

    assert await model.complete("hi") == "hello"


async def test_langchain_chat_model_stringifies_block_content() -> None:
    """Return non-string message content as its string form."""
    content = [{"type": "text", "text": "hello"}]
    model = LangChainChatModel(
        cast("BaseChatModel", StubMessageModel(content)),
    )

    assert await model.complete("hi") == str(content)


def test_factory_creates_models_from_the_catalog() -> None:
    """Create chat models for the default and explicit catalog models."""
    config = ai_config()
    factory = LangChainChatModelFactory(config, ModelCatalog(config))

    assert isinstance(factory.create(), LangChainChatModel)
    assert isinstance(factory.create("gpt-4o"), LangChainChatModel)


def test_factory_rejects_unknown_models() -> None:
    """Raise for model identifiers missing from the catalog."""
    config = ai_config()
    factory = LangChainChatModelFactory(config, ModelCatalog(config))

    with pytest.raises(InvalidModelError, match="not available"):
        factory.create("unknown-model")


def test_factory_rejects_missing_default_model() -> None:
    """Raise when no model is given and no default is configured."""
    config = Config(
        {
            "ai": {"openai": {"api_key": "test-key"}},
            "models": {"catalog": [{"id": "gpt-4o-mini"}]},
        },
    )
    factory = LangChainChatModelFactory(config, ModelCatalog(config))

    with pytest.raises(InvalidModelError, match="not available"):
        factory.create()


async def test_run_workflow_job_runs_through_the_service() -> None:
    """Execute the job against a recording workflow service stub."""
    calls: list[tuple[str, str | None, UUID]] = []
    run_id = uuid4()

    class StubWorkflows:
        async def run(
            self,
            *,
            prompt: str,
            model: str | None = None,
            run_id: UUID,
        ) -> str:
            calls.append((prompt, model, run_id))
            return "done"

    job = RunWorkflowJob(
        prompt="hello",
        model="gpt-4o",
        run_id=run_id,
        user_id=1,
    )

    await job.handle(cast("WorkflowService", StubWorkflows()))

    assert calls == [("hello", "gpt-4o", run_id)]


async def test_run_workflow_action_dispatches_the_job() -> None:
    """Record the run, queue the job and return its identifier."""

    class StubRuns:
        def __init__(self) -> None:
            self.records: list[WorkflowRunRecord] = []

        async def add(
            self,
            record: WorkflowRunRecord,
        ) -> WorkflowRunRecord:
            self.records.append(record)
            return record

        async def find(self, run_id: UUID) -> WorkflowRunRecord | None:
            return None

        async def save(
            self,
            record: WorkflowRunRecord,
        ) -> WorkflowRunRecord:
            return record

    jobs = RecordingJobDispatcher()
    runs = StubRuns()
    action = RunWorkflowAction(
        jobs,
        cast("WorkflowRunRepository", runs),
    )

    run_id = await action.execute(
        prompt="hello",
        model="gpt-4o",
        user_id=1,
    )

    job, delay = jobs.jobs[0]
    assert isinstance(job, RunWorkflowJob)
    assert job.prompt == "hello"
    assert job.model == "gpt-4o"
    assert job.run_id == run_id
    assert job.user_id == 1
    assert job.queue == "ai"
    assert delay == 0.0
    assert runs.records[0].id == run_id
    assert runs.records[0].status == "queued"


async def test_workflow_controller_queues_the_run() -> None:
    """Build the queued-run resource from the action result."""

    class StubAction:
        async def execute(
            self,
            *,
            prompt: str,
            model: str | None = None,
            user_id: int,
        ) -> UUID:
            return uuid4()

    request = RunWorkflowRequest(prompt="hello", model="gpt-4o")
    current = User(id=1, name="Ada", email="ada@example.com", password="hash")

    resource = await WorkflowController().store(
        request,
        current,
        cast("RunWorkflowAction", StubAction()),
    )

    assert resource.run_id


async def test_workflow_controller_shows_owned_run() -> None:
    """Return the persisted run for its owner."""

    class StubRuns:
        async def find(self, run_id: UUID) -> WorkflowRunRecord | None:
            return WorkflowRunRecord(
                id=run_id,
                user_id=1,
                status="completed",
                model="gpt-4o",
                prompt="hello",
                response="hi",
            )

    current = User(id=1, name="Ada", email="ada@example.com", password="hash")

    resource = await WorkflowController().show(
        uuid4(),
        current,
        cast("WorkflowRunRepository", StubRuns()),
    )

    assert resource.status == "completed"
    assert resource.response == "hi"


async def test_workflow_controller_rejects_missing_runs() -> None:
    """Raise not-found when the run does not exist."""

    class StubRuns:
        async def find(self, run_id: UUID) -> WorkflowRunRecord | None:
            return None

    current = User(id=1, name="Ada", email="ada@example.com", password="hash")

    with pytest.raises(WorkflowRunNotFoundError):
        await WorkflowController().show(
            uuid4(),
            current,
            cast("WorkflowRunRepository", StubRuns()),
        )


async def test_memory_checkpointer_is_provided() -> None:
    """Provide an in-memory checkpointer when configured."""
    provider = AiServiceProvider()
    generator = provider.checkpointer(
        Config({"ai": {"checkpoint": "memory"}}),
    )

    saver = await anext(generator)

    assert isinstance(saver, MemorySaver)
    await generator.aclose()


def postgres_database() -> dict[str, Any]:
    """Return the postgres connection mapping shared by AI provider tests."""
    return {
        "default": "postgres",
        "connections": {
            "postgres": {
                "driver": "postgresql+psycopg",
                "username": "cobalt",
                "password": "secret",
                "host": "localhost",
                "port": 5432,
                "database": "cobalt",
            },
        },
    }


def test_postgres_checkpoint_url_strips_the_driver() -> None:
    """Convert the SQLAlchemy URL to a libpq connection string."""
    config = Config({"database": postgres_database()})

    url = postgres_checkpoint_url(config)

    assert url == "postgresql://cobalt:secret@localhost:5432/cobalt"


async def test_postgres_checkpointer_is_provided(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Enter the Postgres saver and run its setup when configured."""

    class FakeSaver:
        """Postgres saver stand-in recording connection and setup."""

        url: str = ""
        setup_called: bool = False

        @classmethod
        def from_conn_string(cls, url: str) -> FakeSaver:
            """Record the connection string and return an instance."""
            cls.url = url
            return cls()

        async def __aenter__(self) -> FakeSaver:
            """Enter the saver context."""
            return self

        async def __aexit__(self, *args: object) -> None:
            """Leave the saver context."""
            return None

        async def setup(self) -> None:
            """Record that setup ran."""
            FakeSaver.setup_called = True

    monkeypatch.setattr(
        "cobalt.app.providers.ai.AsyncPostgresSaver",
        FakeSaver,
    )
    provider = AiServiceProvider()
    generator = provider.checkpointer(
        Config(
            {
                "ai": {"checkpoint": "postgres"},
                "database": postgres_database(),
            },
        ),
    )

    saver = await anext(generator)

    assert isinstance(saver, FakeSaver)
    assert FakeSaver.setup_called
    assert FakeSaver.url == "postgresql://cobalt:secret@localhost:5432/cobalt"
    await generator.aclose()
