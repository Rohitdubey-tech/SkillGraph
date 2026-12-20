"""Tests for authentication, token security, and user profile management."""
from __future__ import annotations

import uuid

from app.services.auth import hash_password, make_token, read_token, verify_password


def test_password_hashing_and_token_roundtrip():
    pw = "s3cure-Passw0rd!"
    hashed = hash_password(pw)
    assert hashed.startswith("pbkdf2$")
    assert verify_password(pw, hashed)
    assert not verify_password("wrong-password", hashed)

    token = make_token(42, ttl=60)
    assert read_token(token) == 42
    assert read_token(token + "tamper") is None
    assert read_token("not-a-token") is None
    assert read_token(make_token(42, ttl=-10)) is None


def test_health_endpoint(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["postings"] > 0
    assert data["database"] == "sqlite"


def test_register_login_me_and_profile_flow(client):
    email = f"pytest-{uuid.uuid4().hex[:8]}@example.com"
    password = "TestPassword123!"

    # Validation failure on short password
    bad = client.post("/api/auth/register", json={"name": "Short", "email": email, "password": "123"})
    assert bad.status_code == 422

    # Register
    reg = client.post("/api/auth/register", json={"name": "Test Analyst", "email": email, "password": password})
    assert reg.status_code == 201
    token = reg.json()["token"]
    assert reg.json()["user"]["email"] == email

    # Duplicate email conflict
    dup = client.post("/api/auth/register", json={"name": "Test Analyst", "email": email, "password": password})
    assert dup.status_code == 409

    # Login failure & success
    bad_login = client.post("/api/auth/login", json={"email": email, "password": "wrong-password"})
    assert bad_login.status_code == 401
    good_login = client.post("/api/auth/login", json={"email": email, "password": password})
    assert good_login.status_code == 200

    # /me requires auth
    assert client.get("/api/auth/me").status_code == 401
    headers = {"Authorization": f"Bearer {token}"}
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == email

    # Profile update & alias normalization
    upd = client.put(
        "/api/profile",
        headers=headers,
        json={
            "headline": "Backend to ML transition",
            "location": "Remote",
            "experience_years": 3.5,
            "target_role": "Data Scientist",
            "skills": ["python", "k8s", "postgres"],
        },
    )
    assert upd.status_code == 200
    profile = upd.json()
    assert profile["headline"] == "Backend to ML transition"
    assert profile["target_role"] == "Data Scientist"
    assert "Python" in profile["skills"]
    assert "Kubernetes" in profile["skills"]
    assert "PostgreSQL" in profile["skills"]

    # Unknown role rejected
    bad_role = client.put("/api/profile", headers=headers, json={"target_role": "Astronaut Wizard"})
    assert bad_role.status_code == 404


def test_demo_auth_endpoint(client):
    res = client.post("/api/auth/demo")
    assert res.status_code == 200
    body = res.json()
    assert body["token"]
    assert body["user"]["email"] == "demo@skillgraph.local"
