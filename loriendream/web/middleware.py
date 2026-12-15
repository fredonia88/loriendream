from typing import Callable

from django.conf import settings
from django.http import HttpRequest, HttpResponse, HttpResponsePermanentRedirect


class CanonicalHostMiddleware:
    """301 *.fly.dev requests to CANONICAL_HOST (no-op when unset)."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:

        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:

        host = request.get_host().split(':')[0]
        if settings.CANONICAL_HOST and host.endswith('.fly.dev'):
            return HttpResponsePermanentRedirect(f'https://{settings.CANONICAL_HOST}{request.get_full_path()}')
        return self.get_response(request)
