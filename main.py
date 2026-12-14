from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from database import get_connection, init_db

app = FastAPI()
init_db()  # prepares database tables when app starts


class AccountCreate(BaseModel):
    name: str


@app.get("/")
def read_root():
    return {"message": "Payments API is running"}


@app.post("/accounts", status_code = 201)  # FASTAPI return HTTP status code 201 when acc is created successfully
def create_account(account: AccountCreate):
    conn = get_connection()
    cursor = conn.execute(
        "INSERT INTO accounts (name, balance) VALUES (?, ?)",  #  ? placeholders keep user input out of SQL string, prevents SQL injection
        (account.name, "0.00"),
    )
    conn.commit()  # saves inserted info
    account_id = cursor.lastrowid
    conn.close()
    return {"id": account_id, "name": account.name, "balance": "0.00"}


@app.get("/accounts/{account_id}")
def get_account(account_id: int):
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM accounts WHERE id = ?", (account_id,)).fetchone()
    conn.close()
    if row is None:
        raise HTTPException(status_code=404, detail="Account not found")
    return {"id": row["id"], "name": row["name"], "balance": row["balance"]}
