import secrets

from django.conf import settings


def is_valid_device_token(token):

    expected_token = settings.SAS_DEVICE_TOKEN

    if not expected_token or not token:
        return False

    return secrets.compare_digest(
        str(token).encode('utf-8'),
        str(expected_token).encode('utf-8')
    )


def authenticate_device_request(request):

    authorization = request.headers.get(
        'Authorization',
        ''
    )

    scheme, _, token = authorization.partition(' ')

    if scheme.lower() != 'bearer':
        return False

    return is_valid_device_token(token)