"""Tests for AI chat models, workflow graphs and runs."""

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
from cobalt.app.exceptions import InvalidModelError
from cobalt.app.http.controllers.workflow import WorkflowController
from cobalt.app.http.requests.run_workflow import RunWorkflowRequest
from cobalt.app.jobs import RunWorkflowJob
from cobalt.app.providers.ai import AiServiceProvider, postgres_checkpoint_url
from cobalt.app.services.model_catalog import ModelCatalog
from cobalt.app.services.workflow import WorkflowService
from cobalt.config import Config
from tests.unit.fakes import RecordingJobDispatcher

if TYPE_CHECKING:
    from langchain_core.language_models.chat_models import BaseChatModel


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


async def test_workflow_service_runs_and_passes_model() -> None:
    """Run the graph through the service with an explicit model."""
    factory = FakeChatModelFactory()
    service = WorkflowService(cast("Any", factory), MemorySaver())

    response = await service.run(prompt="hello", model="gpt-4o")

    assert response == "echo:hello"
    assert factory.models == ["gpt-4o"]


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
    calls: list[tuple[str, str | None]] = []

    class StubWorkflows:
        async def run(
            self,
            *,
            prompt: str,
            model: str | None = None,
        ) -> str:
            calls.append((prompt, model))
            return "done"

    job = RunWorkflowJob(prompt="hello", model="gpt-4o")

    await job.handle(cast("WorkflowService", StubWorkflows()))

    assert calls == [("hello", "gpt-4o")]


async def test_run_workflow_action_dispatches_the_job() -> None:
    """Queue the workflow job and return its identifier."""
    jobs = RecordingJobDispatcher()
    action = RunWorkflowAction(jobs)

    job_id = await action.execute(prompt="hello", model="gpt-4o")

    assert job_id is not None
    job, delay = jobs.jobs[0]
    assert isinstance(job, RunWorkflowJob)
    assert job.prompt == "hello"
    assert job.model == "gpt-4o"
    assert job.queue == "ai"
    assert delay == 0.0


async def test_workflow_controller_queues_the_run() -> None:
    """Build the queued-run resource from the action result."""

    class StubAction:
        async def execute(
            self,
            *,
            prompt: str,
            model: str | None = None,
        ) -> UUID:
            return uuid4()

    request = RunWorkflowRequest(prompt="hello", model="gpt-4o")

    resource = await WorkflowController().store(
        request,
        cast("RunWorkflowAction", StubAction()),
    )

    assert resource.job_id


async def test_memory_checkpointer_is_provided() -> None:
    """Provide an in-memory checkpointer when configured."""
    provider = AiServiceProvider()
    generator = provider.checkpointer(
        Config({"ai": {"checkpoint": "memory"}}),
    )

    saver = await anext(generator)

    assert isinstance(saver, MemorySaver)
    await generator.aclose()


def test_postgres_checkpoint_url_strips_the_driver() -> None:
    """Convert the SQLAlchemy URL to a libpq connection string."""
    config = Config(
        {
            "database": {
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
            },
        },
    )

    url = postgres_checkpoint_url(config)

    assert url == "postgresql://cobalt:secret@localhost:5432/cobalt"
