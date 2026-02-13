import csv
import json
from faker import Faker
from datetime import datetime, timedelta
import random
import uuid

# Initialize Faker
fake = Faker()

# Set a seed for reproducibility (optional)
Faker.seed(42)
random.seed(42)

# ============================================================================
# 1. Generate 100 rows of mock customer data
# ============================================================================
num_customers = 100
customers = []

for user_id in range(1, num_customers + 1):
    # Generate signup date between 2 years ago and today
    signup_date = fake.date_between(start_date='-2y', end_date='today')
    
    customer = {
        'user_id': user_id,
        'name': fake.name(),
        'city': fake.city(),
        'country': fake.country(),
        'signup_date': signup_date.strftime('%Y-%m-%d')
    }
    customers.append(customer)

# Write customers to CSV file
customers_output = '/Users/vincartheoseta/Hacktiv/Phase Z/TAN test/4-end2end/mock_customers.csv'
fieldnames = ['user_id', 'name', 'city', 'country', 'signup_date']

with open(customers_output, 'w', newline='', encoding='utf-8') as csvfile:
    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(customers)

print(f"✓ Generated {num_customers} mock customer records")
print(f"✓ Saved to: {customers_output}")

# ============================================================================
# 2. Generate 1000 rows of mock transaction data with 5% dirty data
# ============================================================================
num_transactions = 1000
dirty_data_percentage = 0.05
num_dirty_records = int(num_transactions * dirty_data_percentage)
dirty_indices = set(random.sample(range(num_transactions), num_dirty_records))

transactions = []
payment_methods = ['credit_card', 'debit_card', 'paypal', 'bank_transfer', 'cryptocurrency']

for transaction_idx in range(num_transactions):
    transaction_id = str(uuid.uuid4())
    timestamp = fake.date_time_between(start_date='-2y', end_date='now')
    
    # Determine if this record should have dirty data
    is_dirty = transaction_idx in dirty_indices
    
    if is_dirty:
        # Introduce dirty data
        dirty_type = random.choice(['negative_amount', 'future_date', 'null_user_id'])
        
        if dirty_type == 'negative_amount':
            user_id = random.randint(1, num_customers)
            product_id = fake.bothify(text='PROD-#####')
            amount = -round(random.uniform(10, 500), 2)  # Negative amount
            timestamp = fake.date_time_between(start_date='-2y', end_date='now')
        elif dirty_type == 'future_date':
            user_id = random.randint(1, num_customers)
            product_id = fake.bothify(text='PROD-#####')
            amount = round(random.uniform(10, 500), 2)
            timestamp = fake.date_time_between(start_date='now', end_date='+1y')  # Future date
        else:  # null_user_id
            user_id = None
            product_id = fake.bothify(text='PROD-#####')
            amount = round(random.uniform(10, 500), 2)
            timestamp = fake.date_time_between(start_date='-2y', end_date='now')
    else:
        # Clean data
        user_id = random.randint(1, num_customers)
        product_id = fake.bothify(text='PROD-#####')
        amount = round(random.uniform(10, 500), 2)
        timestamp = fake.date_time_between(start_date='-2y', end_date='now')
    
    transaction = {
        'transaction_id': transaction_id,
        'user_id': user_id,
        'product_id': product_id,
        'amount': amount,
        'timestamp': timestamp.isoformat(),
        'payment_method': random.choice(payment_methods)
    }
    transactions.append(transaction)

# Write transactions to JSON file
transactions_output = '/Users/vincartheoseta/Hacktiv/Phase Z/TAN test/4-end2end/mock_transactions.json'
with open(transactions_output, 'w', encoding='utf-8') as jsonfile:
    json.dump(transactions, jsonfile, indent=2)

print(f"✓ Generated {num_transactions} mock transaction records")
print(f"✓ Included {num_dirty_records} dirty records ({dirty_data_percentage*100}%)")
print(f"✓ Saved to: {transactions_output}")
