"""Registered service providers.

Mirrors Laravel's ``bootstrap/providers.php``: the list of providers the
framework should load.
"""

from dishka import Provider

from cobalt.app.providers import (
    AppServiceProvider,
    AuthServiceProvider,
    DatabaseServiceProvider,
    EventServiceProvider,
)

PROVIDERS: list[type[Provider]] = [
    AppServiceProvider,
    DatabaseServiceProvider,
    AuthServiceProvider,
    EventServiceProvider,
]
