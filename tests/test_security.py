
from fastapi import HTTPException
from app.services.security import get_current_user_optional

from app.services.security import (
    hash_password,
    verify_password,
    create_access_token,
    generate_short_code,
)


def test_hash_and_verify_password():
    password = "mypassword123"
    hashed = hash_password(password)

    assert hashed != password
    assert verify_password(password, hashed) is True
    assert verify_password("wrongpassword", hashed) is False


def test_create_access_token():
    token = create_access_token("testuser")
    assert isinstance(token, str)
    assert len(token) > 10


def test_generate_short_code():
    code1 = generate_short_code()
    code2 = generate_short_code()

    assert isinstance(code1, str)
    assert isinstance(code2, str)
    assert len(code1) == 6
    assert len(code2) == 6
    assert code1 != code2

def test_get_current_user_optional_without_credentials():
    result = get_current_user_optional(credentials=None, db=None)
    assert result is None