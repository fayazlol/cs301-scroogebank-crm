# file: mock_transactions.py
import random, time, json, os
from datetime import datetime

TRANSACTIONS_DIR = "/home/ec2-user/sftp/transactions"

os.makedirs(TRANSACTIONS_DIR, exist_ok=True)

def generate_mock_data():
    now = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    client_id = f"C{random.randint(1, 1000)}"
    transaction_type = random.choice(["Deposit", "Withdrawal"])
    amount = round(random.uniform(100, 5000), 2)
    status = random.choice(["Completed", "Pending", "Failed"])

    return {
	"client_id": client_id,
        "transaction": transaction_type,
        "amount": amount,
        "date": now,
        "status": status
    }

if __name__ == "__main__":
    while True:
        # Generate a batch of 5–20 transactions
        num_entries = random.randint(5, 20)
        print(f"Generating {num_entries} transactions...")

        batch = [generate_mock_data() for _ in range(num_entries)]

        # Create one JSON file for the whole batch
        filename = f"transactions_{int(time.time())}.json"
        filepath = os.path.join(TRANSACTIONS_DIR, filename)

        with open(filepath, "w") as f:
            json.dump(batch, f, indent=4)

        print(f"Saved batch to {filepath}\n")

        # Wait 15 seconds before generating the next batch
        time.sleep(15)

