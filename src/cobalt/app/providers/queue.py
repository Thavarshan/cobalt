"""Queue service provider.

This module implements the queue service provider.
"""

# Dishka overloads are partially unknown under strict mode.
# pyright: reportUnknownVariableType=false

from dishka import AsyncContainer, Provider, Scope, provide
from sqlalchemy.ext.asyncio import AsyncEngine

from cobalt.app.contracts.job_dispatcher import JobDispatcher
from cobalt.app.queue.database_queue import DatabaseQueue
from cobalt.app.queue.dispatcher import QueueDispatcher
from cobalt.app.queue.job_repository import JobRepository
from cobalt.app.queue.worker import QueueWorker
from cobalt.config import Config


class QueueServiceProvider(Provider):
    """Bind job persistence, dispatching and worker execution.

    Job persistence, dispatching, and worker execution are bound
    into the container.
    """

    job_repository = provide(JobRepository, scope=Scope.REQUEST)

    @provide(scope=Scope.REQUEST)
    def job_dispatcher(self, jobs: JobRepository) -> JobDispatcher:
        """Expose queued dispatch through its contract.

        Args:
            jobs: Jobs to dispatch.

        Returns:
            Queued dispatch through its contract.
        """
        return QueueDispatcher(jobs)

    @provide(scope=Scope.APP)
    def queue(self, engine: AsyncEngine, config: Config) -> DatabaseQueue:
        """Create the worker-side database queue.

        Args:
            engine: Async database engine.
            config: Application configuration.

        Returns:
            The worker-side database queue.
        """
        return DatabaseQueue(
            engine,
            retry_after=config.get_float("queue.retry_after", 90),
        )

    @provide(scope=Scope.APP)
    def worker(
        self,
        queue: DatabaseQueue,
        container: AsyncContainer,
        config: Config,
    ) -> QueueWorker:
        """Create the queue worker using configured concurrency.

        Args:
            queue: Name of the queue.
            container: Dishka container.
            config: Application configuration.

        Returns:
            The queue worker using configured concurrency.
        """
        return QueueWorker(
            queue,
            container,
            concurrency=config.get_int("queue.concurrency", 4),
            poll_interval=config.get_float("queue.poll_interval", 0.5),
            gc_every_jobs=config.get_int("queue.gc_every_jobs", 100),
        )
