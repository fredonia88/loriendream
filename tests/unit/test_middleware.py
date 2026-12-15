import pytest
from django.http import HttpResponse
from django.test import RequestFactory
from pytest_django.fixtures import Settings
from web.middleware import CanonicalHostMiddleware

mw = CanonicalHostMiddleware(lambda r: HttpResponse('ok'))


@pytest.mark.parametrize('host, canonical, status', [
    ('loriendream.fly.dev', 'loriendream.com', 301),
    ('www.loriendream.com', 'loriendream.com', 200),
    ('loriendream.fly.dev', None, 200),
])
def test_canonical_host(settings: Settings, host: str, canonical: str | None, status: int) -> None:
    settings.CANONICAL_HOST = canonical
    settings.ALLOWED_HOSTS = ['*']
    resp = mw(RequestFactory().get('/bls/?x=1', HTTP_HOST=host))
    assert resp.status_code == status
    if status == 301:
        assert resp['Location'] == 'https://loriendream.com/bls/?x=1'
