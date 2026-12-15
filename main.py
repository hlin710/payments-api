from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from database import get_connection, init_db
from decimal import Decimal

app = FastAPI()
init_db()  # prepares database tables when app starts


class AccountCreate(BaseModel):
    name: str

class AmountRequest(BaseModel):
    # gt = greater than, so 0 and negative rejected.
    amount: Decimal = Field(gt = 0, max_digits = 12, decimal_places =  2)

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
    if row is None:     # no match for account id
        raise HTTPException(status_code=404, detail="Account not found")
    return {"id": row["id"], "name": row["name"], "balance": row["balance"]}

@app.post("/accounts/{account_id}/deposit")
def deposit(account_id: int, body: AmountRequest):
    conn = get_connection()
    row = conn.execute("SELECT * FROM accounts WHERE id = ?", (account_id,)).fetchone()
    if row is None:     # no match for account id
        conn.close()
        raise HTTPException(status_code=404, detail="Account not found")

    # balances stored as text, so convert to Decimal for math
    new_balance = Decimal(row["balance"]) + body.amount

    conn.execute("UPDATE accounts SET balance = ? WHERE id = ?", (str(new_balance), account_id),)
    conn.execute("INSERT INTO transactions(account_id, type, amount) VALUES (?, ?, ?)", (account_id, "deposit", str(body.amount)),)
    conn.commit() # save both changes
    conn.close()
    return{"id": account_id, "balance": str(new_balance)}
