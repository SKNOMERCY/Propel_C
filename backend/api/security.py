from datetime import timedelta

from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse
from django.utils import timezone
from rest_framework.authentication import TokenAuthentication
from rest_framework.exceptions import AuthenticationFailed, ParseError
from rest_framework.parsers import JSONParser
from rest_framework.throttling import BaseThrottle


def token_expired(token):
    return token.created < timezone.now() - timedelta(days=settings.PROPEL_TOKEN_TTL_DAYS)


class ExpiringTokenAuthentication(TokenAuthentication):
    """Token auth where a token stops working after PROPEL_TOKEN_TTL_DAYS.

    A stolen or forgotten token can no longer be used forever."""

    def authenticate_credentials(self, key):
        user, token = super().authenticate_credentials(key)
        if token_expired(token):
            token.delete()
            raise AuthenticationFailed('Your session has expired. Please sign in again.')
        return user, token


def client_ident(request):
    # Same client-address logic as DRF throttles, so NUM_PROXIES is honoured behind a proxy.
    return BaseThrottle().get_ident(request) or 'unknown'


class ObjectJSONParser(JSONParser):
    def parse(self, stream, media_type=None, parser_context=None):
        data = super().parse(stream, media_type, parser_context)
        if not isinstance(data, dict):
            raise ParseError('Send a JSON object.')
        return data


def admin_login_limit(get_response):
    def middleware(request):
        if request.method == 'POST' and request.path_info == '/' + settings.ADMIN_PATH + 'login/':
            key = 'admin-login:' + client_ident(request)
            if cache.add(key, 1, timeout=60):
                count = 1
            else:
                try:
                    count = cache.incr(key)
                except ValueError:
                    count = 1
            if count > 10:
                return HttpResponse('Try again in one minute.', status=429, headers={'Retry-After': '60'})
        return get_response(request)
    return middleware


def api_no_store(get_response):
    """API answers are personal by default: never let a browser or shared cache keep them.

    A view that returns public data can set its own Cache-Control header to opt in to caching."""
    def middleware(request):
        response = get_response(request)
        if request.path_info.startswith('/api/') and not response.has_header('Cache-Control'):
            response['Cache-Control'] = 'private, no-store'
        return response
    return middleware


BUSY_MESSAGE = 'Propel is busy right now. Please try again shortly.'


def limit_concurrency(name, max_running):
    """Run at most `max_running` copies of an expensive view at once in each server process.

    Extra requests get an immediate 503 with Retry-After instead of queuing until the server runs out of workers."""
    import functools
    import threading
    gate = threading.BoundedSemaphore(max_running)

    def decorate(view):
        @functools.wraps(view)
        def wrapped(*args, **kwargs):
            if not gate.acquire(blocking=False):
                from rest_framework.response import Response
                return Response({'error': BUSY_MESSAGE}, status=503, headers={'Retry-After': '10'})
            try:
                return view(*args, **kwargs)
            finally:
                gate.release()
        return wrapped
    return decorate


# Password hashing is deliberately slow (about a second of CPU on a small server), so cap it per process.
password_gate = limit_concurrency('passwords', 2)
# Calls to outside services (GitHub, Codeforces, Adzuna) and resume parsing can each take seconds.
outside_gate = limit_concurrency('outside', 3)
resume_gate = limit_concurrency('resume', 2)
