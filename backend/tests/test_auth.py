"""Authentication integration tests."""

import uuid

import pytest

from app.services.email_delivery import _memory_sender

pytestmark = pytest.mark.asyncio


async def test_register_farmer_and_login(client):
    email = f"farmer-{uuid.uuid4().hex[:8]}@example.com"
    password = "securepass123"
    _memory_sender.messages.clear()

    register_response = await client.post(
        "/api/v1/auth/register/farmer",
        json={
            "email": email,
            "password": password,
            "display_name": "Test Farmer",
            "state": "Maharashtra",
        },
    )
    assert register_response.status_code == 202
    assert register_response.json() == {
        "message": "If registration can proceed, verification instructions will be sent."
    }
    verification_token = _memory_sender.messages[0].text.split("token=", 1)[1]
    assert (await client.post(
        "/api/v1/auth/email/verification/confirm", json={"token": verification_token}
    )).status_code == 204

    login_response = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login_response.status_code == 200
    login_data = login_response.json()
    assert login_data["access_token"]
    assert login_data["role"] == "farmer"

    me_response = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {login_data['access_token']}"},
    )
    assert me_response.status_code == 200
    me_data = me_response.json()
    assert me_data["email"] == email
    assert me_data["role"] == "farmer"


async def test_register_buyer_and_access_profile(client):
    email = f"buyer-{uuid.uuid4().hex[:8]}@example.com"
    password = "securepass123"

    _memory_sender.messages.clear()
    register_response = await client.post(
        "/api/v1/auth/register/buyer",
        json={
            "email": email,
            "password": password,
            "display_name": "Test Buyer",
            "organization": "Agri Traders",
        },
    )
    assert register_response.status_code == 202
    verification_token = _memory_sender.messages[0].text.split("token=", 1)[1]
    assert (await client.post(
        "/api/v1/auth/email/verification/confirm", json={"token": verification_token}
    )).status_code == 204
    token = (await client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )).json()["access_token"]

    profile_response = await client.get(
        "/api/v1/buyers/profile",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert profile_response.status_code == 200
    profile = profile_response.json()
    assert profile["display_name"] == "Test Buyer"
    assert profile["organization"] == "Agri Traders"


async def test_duplicate_email_registration_is_generic(client):
    email = f"dup-{uuid.uuid4().hex[:8]}@example.com"
    payload = {
        "email": email,
        "password": "securepass123",
        "display_name": "Duplicate User",
    }

    _memory_sender.messages.clear()
    first = await client.post("/api/v1/auth/register/farmer", json=payload)
    assert first.status_code == 202

    second = await client.post("/api/v1/auth/register/farmer", json=payload)
    assert second.status_code == 202
    assert second.json() == first.json()
