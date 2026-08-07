import pytest
from backend.models.user import User

def test_user_registration_and_login(client, db_session):
    # 1. Register a new user
    reg_response = client.post("/api/v1/auth/register?email=user@example.com&password=secretpassword123")
    assert reg_response.status_code == 200
    data = reg_response.json()
    assert data["message"] == "User created"
    assert "user_id" in data

    # 2. Verify in DB that hashed_password was saved and not empty
    user = db_session.query(User).filter(User.email == "user@example.com").first()
    assert user is not None
    assert user.hashed_password is not None
    assert user.hashed_password != "secretpassword123"

    # 3. Test Login with CORRECT password
    login_response = client.post(
        "/api/v1/auth/login",
        data={"username": "user@example.com", "password": "secretpassword123"}
    )
    assert login_response.status_code == 200
    token_data = login_response.json()
    assert "access_token" in token_data
    assert token_data["token_type"] == "bearer"

    # 4. Test Login with INCORRECT password
    bad_login = client.post(
        "/api/v1/auth/login",
        data={"username": "user@example.com", "password": "wrongpassword"}
    )
    assert bad_login.status_code == 401

    # 5. Test Register existing email failure
    dup_reg = client.post("/api/v1/auth/register?email=user@example.com&password=anotherpassword")
    assert dup_reg.status_code == 400
