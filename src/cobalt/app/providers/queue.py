"""Queue service provider."""

from dishka import AsyncContainer, Provider, Scope, provide
from sqlalchemy.ext.asyncio import AsyncEngine

from cobalt.app.contracts.job_dispatcher import JobDispatcher
from cobalt.app.queue.database_queue import DatabaseQueue
from cobalt.app.queue.dispatcher import QueueDispatcher
from cobalt.app.queue.job_repository import JobRepository
from cobalt.app.queue.worker import QueueWorker
from cobalt.config import Config


class QueueServiceProvider(Provider):
    """Bind job persistence, dispatching and worker execution."""

    job_repository = provide(JobRepository, scope=Scope.REQUEST)

    @provide(scope=Scope.REQUEST)
    def job_dispatcher(self, jobs: JobRepository) -> JobDispatcher:
        """Expose queued dispatch through its contract."""
        return QueueDispatcher(jobs)

    @provide(scope=Scope.APP)
    def queue(self, engine: AsyncEngine, config: Config) -> DatabaseQueue:
        """Create the worker-side database queue."""
        return DatabaseQueue(
            engine,
            retry_after=float(config.get("queue.retry_after", 90)),
        )

    @provide(scope=Scope.APP)
    def worker(
        self,
        queue: DatabaseQueue,
        container: AsyncContainer,
        config: Config,
    ) -> QueueWorker:
        """Create the queue worker using configured concurrency."""
        return QueueWorker(
            queue,
            container,
            concurrency=int(config.get("queue.concurrency", 4)),
            poll_interval=float(config.get("queue.poll_interval", 0.5)),
        )
