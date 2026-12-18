import pytest
from fastapi.testclient import TestClient

import database
from main import app

@pytest.fixture
def client(tmp_path, monkeypatch):
    # Point the app at a throwaway database so real data is never touched
    monkeypatch.setattr(database, "DB_NAME", str(tmp_path / "test.db"))
    database.init_db()
    return TestClient(app)


def test_create_account(client):
    response = client.post("/accounts", json={"name": "Harry"})
    assert response.status_code == 201      # 201 = Created, new account was made
    data = response.json()
    assert data["name"] == "Harry"
    assert data["balance"] == "0.00"

def test_deposit(client):
    client.post("/accounts", json={"name": "Harry"})    # create account
    response = client.post("/accounts/1/deposit", json={"amount": 25.50})
    assert response.status_code == 200      # 200 = OK, request succeeded
    assert response.json()["balance"] == "25.50"

def test_get_account_not_found(client):
    response = client.get("/accounts/999")
    assert response.status_code == 404       # 404 = Not Found, no account with that id
    assert response.json()["detail"] == "Account not found"

def test_negative_deposit(client):
    client.post("/accounts", json={"name": "Harry"})
    response = client.post("/accounts/1/deposit", json={"amount": -5})
    assert response.status_code == 422      # 422 = validation failed (amount must be greater than 0)
    account = client.get("/accounts/1")
    assert account.json()["balance"] == "0.00"  # check account was left untouched

def test_withdraw_insufficient_funds(client):
    client.post("/accounts", json={"name": "Harry"})
    response = client.post("/accounts/1/deposit", json={"amount": 10})  # deposit 10
    assert response.status_code == 200
    response = client.post("/accounts/1/withdraw", json={"amount": 50})  # withdraw 50
    assert response.status_code == 400      # 400 = valid request, but not allowed (insufficient funds)
    account = client.get("/accounts/1")
    assert account.json()["balance"] == "10.00"  # check account was left untouched

def test_transfer(client):
    client.post("/accounts", json={"name": "Harry"})
    response = client.post("/accounts/1/deposit", json={"amount": 10})  # deposit 10
    assert response.status_code == 200
    client.post("/accounts", json={"name": "John"})
    response = client.post("/transfers", json={"from_account_id": 1, "to_account_id": 2, "amount": 4})
    assert response.status_code == 200
    account = client.get("/accounts/1")
    assert account.json()["balance"] == "6.00"
    account = client.get("/accounts/2")
    assert account.json()["balance"] == "4.00"

def test_transaction_history(client):
    client.post("/accounts", json={"name": "Harry"})
    response = client.post("/accounts/1/deposit", json={"amount": 35.00})  # deposit 35
    assert response.status_code == 200
    history = client.get("/accounts/1/transactions")
    assert history.status_code == 200
    transactions = history.json()["transactions"]
    assert len(transactions) == 1
    assert transactions[0]["type"] == "deposit"
    assert transactions[0]["amount"] == "35.00"         # amount always shown with two decimals

def test_history_amount_has_two_decimals(client):
    client.post("/accounts", json={"name": "Harry"})
    client.post("/accounts/1/deposit", json={"amount": 35.5})
    history = client.get("/accounts/1/transactions")
    assert history.json()["transactions"][0]["amount"] == "35.50"