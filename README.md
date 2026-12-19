# Payments API

A REST API for managing simple bank accounts. Built in Python with FastAPI and SQLite. Users can create accounts, deposit and withdraw money, transfer between accounts, and view transaction history.

Balances are handled with exact decimal math. The project includes automated tests written with pytest.

## Setup

1. Clone the repository and open the folder:

    ```
    git clone https://github.com/hlin710/payments-api.git
    ```

2. Create a virtual environment:

    ```
    python -m venv .venv
    ```

3. Activate it:

    ```
    .venv\Scripts\Activate.ps1
    ```

    - If PowerShell says running scripts is disabled, run this once, then activate again:

        ```
        Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
        ```

    - On Mac or Linux, activate with this instead:

        ```
        source .venv/bin/activate
        ```


4. Install dependencies:

    ```
    pip install -r requirements.txt
    ```

5. Start the server, then open `http://127.0.0.1:8000/docs`:

    ```
    uvicorn main:app --reload
    ```

    Press Ctrl+C in the terminal to stop the server.

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | / | Confirms the API is running |
| POST | /accounts | Creates an account |
| GET | /accounts/{account_id} | Returns an account's name and balance |
| POST | /accounts/{account_id}/deposit | Deposits money into an account |
| POST | /accounts/{account_id}/withdraw | Withdraws money from an account |
| POST | /transfers | Moves money between accounts (both accounts must exist) |
| GET | /accounts/{account_id}/transactions | Lists all past transactions for an account |

## Running Tests

With the virtual environment activated (Setup step 3), run:

```
pytest
```

All tests should pass.

## Design Notes

- **Balances stored as text, calculated with `Decimal`:** Balances and transaction amounts are stored as text, converted to Python's `Decimal` for calculations, and converted back to text to be saved. Regular floating-point numbers can give rounding errors (for example, `0.1 + 0.2` gives `0.30000000000000004`), and SQLite has no exact decimal type, so text keeps the stored value exact.
- **SQL injection protection:** Queries use `?` placeholders instead of building SQL from user input, so anything a user sends is treated as data and never as SQL code.
- **Isolated tests:** The tests run against a temporary database created for each test, so they never touch the real `payments.db` and every test starts from an empty database.