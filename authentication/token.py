from django.middleware.csrf import get_token

def generate_csrf_token(request):
    """
    Generate and return a CSRF token for the given request.
    """
    return get_token(request)
