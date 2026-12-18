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

class TransferRequest(BaseModel):
    from_account_id: int
    to_account_id: int
    amount: Decimal = Field(gt = 0, max_digits = 12, decimal_places = 2)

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
    row = conn.execute("SELECT * FROM accounts WHERE id = ?", (account_id,)).fetchone()
    conn.close()
    if row is None:     # no account with this id
        raise HTTPException(status_code=404, detail="Account not found")
    return {"id": row["id"], "name": row["name"], "balance": row["balance"]}


@app.post("/accounts/{account_id}/deposit")
def deposit(account_id: int, body: AmountRequest):
    conn = get_connection()
    row = conn.execute("SELECT * FROM accounts WHERE id = ?", (account_id,)).fetchone()
    if row is None:     # no account with this id
        conn.close()
        raise HTTPException(status_code=404, detail="Account not found")

    # balances stored as text, so convert to Decimal for math
    new_balance = Decimal(row["balance"]) + body.amount

    conn.execute("UPDATE accounts SET balance = ? WHERE id = ?", (str(new_balance), account_id),)
    conn.execute("INSERT INTO transactions(account_id, type, amount) VALUES (?, ?, ?)", (account_id, "deposit", str(body.amount.quantize(Decimal("0.01")))),)
    conn.commit() # save both changes
    conn.close()
    return {"id": account_id, "balance": str(new_balance)}


@app.post("/accounts/{account_id}/withdraw")
def withdraw(account_id: int, body: AmountRequest):
    conn = get_connection()
    row = conn.execute("SELECT * FROM accounts WHERE id = ?", (account_id,)).fetchone()
    if row is None:     # no account with this id
        conn.close()
        raise HTTPException(status_code=404, detail="Account not found")

    # balances stored as text, so convert to Decimal for math
    new_balance = Decimal(row["balance"]) - body.amount
    if new_balance < 0:     # withdrawal amount exceeds available funds
        conn.close()
        raise HTTPException(status_code=400, detail="Insufficient funds")

    conn.execute("UPDATE accounts SET balance = ? WHERE id = ?", (str(new_balance), account_id),)
    conn.execute("INSERT INTO transactions(account_id, type, amount) VALUES (?, ?, ?)", (account_id, "withdrawal", str(body.amount.quantize(Decimal("0.01")))),)
    conn.commit() # save both changes
    conn.close()
    return {"id": account_id, "balance": str(new_balance)}

@app.post("/transfers")
def transfer(body: TransferRequest):
    conn = get_connection()
    from_row = conn.execute("SELECT * FROM accounts WHERE id = ?", (body.from_account_id,)).fetchone()
    to_row = conn.execute("SELECT * FROM accounts WHERE id = ?", (body.to_account_id,)).fetchone()

    if (from_row is None) or (to_row is None):          # an account id doesnt exist
        conn.close()
        raise HTTPException(status_code=404, detail ="Account not found")

    if body.from_account_id == body.to_account_id:  # same id
        conn.close()
        raise HTTPException(status_code=400, detail="Cannot transfer to the same account")

    # balances stored as text, so convert to Decimal for math
    from_balance = Decimal(from_row["balance"]) - body.amount       # from account id
    to_balance = Decimal(to_row["balance"]) + body.amount         # to account id

    if from_balance < 0:     # withdrawal amount exceeds available funds
        conn.close()
        raise HTTPException(status_code=400, detail="Insufficient funds")

    conn.execute("UPDATE accounts SET balance = ? WHERE id = ?", (str(from_balance), body.from_account_id),)
    conn.execute("UPDATE accounts SET balance = ? WHERE id = ?", (str(to_balance), body.to_account_id),)
    conn.execute(
    "INSERT INTO transactions (account_id, type, amount) VALUES (?, ?, ?)",
    (body.from_account_id, "transfer_out", str(body.amount.quantize(Decimal("0.01")))),)

    conn.execute(
    "INSERT INTO transactions (account_id, type, amount) VALUES (?, ?, ?)",
    (body.to_account_id, "transfer_in", str(body.amount.quantize(Decimal("0.01")))),)

    conn.commit() # save all four changes
    conn.close()
    return {
    "from_account_id": body.from_account_id,
    "from_balance": str(from_balance),
    "to_account_id": body.to_account_id,
    "to_balance": str(to_balance),}

@app.get("/accounts/{account_id}/transactions")
def get_transactions(account_id: int):
    conn = get_connection()
    row = conn.execute("SELECT * FROM accounts WHERE id = ?", (account_id,)).fetchone()
    if row is None:     # no account with this id
        conn.close()
        raise HTTPException(status_code=404, detail="Account not found")

    rows = conn.execute("SELECT * FROM transactions WHERE account_id = ?", (account_id,)).fetchall()
    conn.close()

    transactions = []
    for r in rows:
        transactions.append(
            {"id": r["id"],
            "type": r["type"],
            "amount": r["amount"],
            "created_at": r["created_at"]}
            )

    return {"account_id": account_id, "transactions": transactions}
