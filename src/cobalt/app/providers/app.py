"""Application service provider.

This module implements the application service provider.
"""

# Dishka overloads are partially unknown under strict mode.
# pyright: reportUnknownVariableType=false

from dishka import Provider, Scope, provide

from cobalt.app.actions.delete_user import DeleteUserAction
from cobalt.app.actions.login import LoginUserAction
from cobalt.app.actions.register_user import RegisterUserAction
from cobalt.app.actions.run_workflow import RunWorkflowAction
from cobalt.app.actions.update_user import UpdateUserAction
from cobalt.app.contracts.cache import Cache
from cobalt.app.contracts.event_dispatcher import (
    EventDispatcher,
)
from cobalt.app.contracts.hasher import Hasher
from cobalt.app.contracts.user_manager import UserManager
from cobalt.app.contracts.user_repository import UserRepository
from cobalt.app.repositories.user import SqlUserRepository
from cobalt.app.services.model_catalog import ModelCatalog
from cobalt.app.services.user import UserService
from cobalt.app.support.hashing import BcryptHasher
from cobalt.config import Config, load_config


class AppServiceProvider(Provider):
    """Binds configuration, repositories, services and actions.

    The configuration, repositories, services and actions is bound.
    """

    @provide(scope=Scope.APP)
    def config(self) -> Config:
        """Provide the loaded YAML configuration repository.

        Returns:
            The loaded YAML configuration repository.
        """
        return load_config()

    @provide(scope=Scope.APP)
    def hasher(self) -> Hasher:
        """Provide the configured password hasher.

        Returns:
            The configured password hasher.
        """
        return BcryptHasher()

    sql_user_repository = provide(SqlUserRepository, scope=Scope.REQUEST)

    @provide(scope=Scope.REQUEST)
    def user_repository(
        self,
        repository: SqlUserRepository,
    ) -> UserRepository:
        """Expose the SQL repository through its contract.

        Args:
            repository: Repository dependency.

        Returns:
            The SQL repository through its contract.
        """
        return repository

    @provide(scope=Scope.REQUEST)
    def user_service(
        self,
        repository: UserRepository,
        hasher: Hasher,
        events: EventDispatcher,
        cache: Cache,
    ) -> UserService:
        """Build the user service with the shared cache.

        Args:
            repository: SQL user repository.
            hasher: Password hasher.
            events: Event dispatcher.
            cache: Cache holding user snapshots.

        Returns:
            The user service bound to the shared cache.
        """
        return UserService(
            users=repository,
            hasher=hasher,
            events=events,
            cache=cache,
        )

    model_catalog = provide(ModelCatalog, scope=Scope.APP)

    @provide(scope=Scope.REQUEST)
    def user_manager(self, service: UserService) -> UserManager:
        """Expose the user service through its contract.

        Args:
            service: User service supplied by the caller.

        Returns:
            The user service through its contract.
        """
        return service

    update_user_action = provide(UpdateUserAction, scope=Scope.REQUEST)
    delete_user_action = provide(DeleteUserAction, scope=Scope.REQUEST)
    register_user_action = provide(RegisterUserAction, scope=Scope.REQUEST)
    login_user_action = provide(LoginUserAction, scope=Scope.REQUEST)
    run_workflow_action = provide(RunWorkflowAction, scope=Scope.REQUEST)
