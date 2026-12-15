import pytest
from django.apps import apps
from django.db import connection
from pytest_django.fixtures import Settings
from pytest_django.plugin import DjangoDbBlocker


@pytest.fixture(scope='session')
def django_db_setup(django_db_setup: None, django_db_blocker: DjangoDbBlocker) -> None:
    """Create tables for unmanaged (ETL-owned) models in the test db."""

    with django_db_blocker.unblock(), connection.schema_editor() as editor:
        for model in apps.get_app_config('web').get_models():
            if not model._meta.managed:
                editor.create_model(model)


@pytest.fixture(autouse=True)
def _plain_static(settings: Settings) -> None:
    """Skip the WhiteNoise manifest (needs collectstatic)."""

    settings.STORAGES = {**settings.STORAGES, 'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}}
