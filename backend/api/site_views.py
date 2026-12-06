from django.conf import settings
from django.http import HttpResponseNotFound, JsonResponse


def not_found(request, exception=None):
    """Unknown addresses: JSON for the API, the site's own 404 page for everything else."""
    if request.path_info.startswith('/api/'):
        return JsonResponse({'error': 'Not found.'}, status=404)
    page = settings.FRONTEND_DIST / '404.html'
    try:
        html = page.read_text(encoding='utf-8')
    except OSError:
        html = '<!DOCTYPE html><title>Page not found | Propel</title><h1>Page not found</h1><p><a href="/">Back to Propel</a></p>'
    response = HttpResponseNotFound(html)
    response['Cache-Control'] = 'no-cache'
    return response
