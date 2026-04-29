from app.api.errors import api_error


def test_api_error_builds_http_exception():
    exc = api_error(409, "conflict", "Resource is busy")
    assert exc.status_code == 409
    assert isinstance(exc.detail, dict)
    assert exc.detail["code"] == "conflict"
    assert exc.detail["message"] == "Resource is busy"

