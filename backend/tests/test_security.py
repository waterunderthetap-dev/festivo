"""Подпись initData и токены билетов."""
import time

from app.security import (
    issue_ticket_token,
    validate_init_data,
    verify_ticket_token,
    verify_webhook_secret,
)


def test_valid_init_data(make_init_data):
    parsed = validate_init_data(make_init_data(user_id=42))
    assert parsed is not None
    assert parsed["user"]["id"] == 42


def test_tampered_init_data(make_init_data):
    raw = make_init_data(user_id=42).replace("id%22%3A+42", "id%22%3A+43")
    assert validate_init_data(raw) is None


def test_expired_init_data(make_init_data):
    assert validate_init_data(make_init_data(age=60 * 60 * 48)) is None


def test_garbage_init_data():
    assert validate_init_data("") is None
    assert validate_init_data("hash=abc") is None
    assert validate_init_data("user=1&hash=deadbeef") is None


def test_ticket_token_roundtrip():
    token = issue_ticket_token(7, 3, "abcd")
    payload = verify_ticket_token(token)
    assert payload["t"] == 7 and payload["e"] == 3


def test_ticket_token_tampering():
    token = issue_ticket_token(7, 3, "abcd")
    body, _, signature = token.rpartition(".")
    assert verify_ticket_token(body + ".AAAA") is None
    assert verify_ticket_token("nonsense") is None
    assert verify_ticket_token("") is None


def test_ticket_token_is_stable():
    token = issue_ticket_token(1, 1, "x")
    assert verify_ticket_token(token) is not None
    time.sleep(0.01)
    assert verify_ticket_token(token) is not None


def test_webhook_secret():
    assert verify_webhook_secret("test-webhook-secret") is True
    assert verify_webhook_secret("wrong") is False
    assert verify_webhook_secret(None) is False
