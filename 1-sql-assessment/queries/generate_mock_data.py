#!/usr/bin/env python3
"""
Mock data generator for retail database tables using Faker.
Generates mock data and loads it into PostgreSQL database.
"""

import random
from datetime import datetime, timedelta
from decimal import Decimal
import csv
from faker import Faker
import psycopg2
from psycopg2.extras import execute_values
import os

fake = Faker()

# Configuration
NUM_ROWS = 10
START_DATE = datetime(2020, 1, 1)
END_DATE = datetime(2026, 1, 31)

# Global lists to maintain referential integrity
branch_codes = []
staff_ids = []
product_codes = []
transaction_ids = []


def random_date(start=START_DATE, end=END_DATE):
    """Generate a random date between start and end."""
    time_delta = end - start
    random_days = random.randint(0, time_delta.days)
    return start + timedelta(days=random_days)


def generate_branch_details():
    """Generate branch_details table with 10 rows."""
    global branch_codes
    data = []
    
    regions = [1, 2, 3, 4, 5]
    
    for i in range(NUM_ROWS):
        branch_code = f"BR{str(i+1).zfill(3)}"
        branch_codes.append(branch_code)
        
        operation_start_date = random_date(START_DATE, datetime(2022, 12, 31))
        
        # last_renovation_date must be later than operation_start_date or NULL
        last_renovation_date = None
        if random.random() > 0.3:  # 70% chance of having renovation date
            last_renovation_date = random_date(operation_start_date + timedelta(days=100), END_DATE)
        
        data.append({
            'branch_code': branch_code,
            'branch_name': f"{fake.city()} Branch",
            'region_id': random.choice(regions),
            'operation_start_date': operation_start_date.strftime('%Y-%m-%d'),
            'is_active': random.choice([True, False]),
            'max_capacity': random.randint(500, 5000),
            'last_renovation_date': last_renovation_date.strftime('%Y-%m-%d') if last_renovation_date else None
        })
    
    return data


def generate_staff_records(branch_codes):
    """Generate staff_records table with 50 rows."""
    global staff_ids
    data = []
    
    roles = ['MGR', 'AST', 'CSR', 'STOCK', 'ADMIN']
    
    # First pass: create all staff and collect their IDs
    temp_staff = []
    for i in range(100):
        staff_id = f"STF{str(i+1).zfill(5)}"
        staff_ids.append(staff_id)
        
        join_date = random_date(START_DATE, datetime(2025, 6, 30))
        
        # resignation_date must be later than join_date or NULL
        resignation_date = None
        if random.random() > 0.8:  # 20% chance of having resigned
            resignation_date = random_date(join_date + timedelta(days=15), END_DATE)
        
        temp_staff.append({
            'staff_id': staff_id,
            'branch_code': random.choice(branch_codes),
            'join_date': join_date.strftime('%Y-%m-%d'),
            'role_code': random.choice(roles),
            'base_salary': Decimal(str(round(random.uniform(20000, 80000), 2))),
            'supervisor_id': None,  # Will be assigned in second pass
            'resignation_date': resignation_date.strftime('%Y-%m-%d') if resignation_date else None,
            'performance_score': Decimal(str(round(random.uniform(1.0, 5.0), 2)))
        })
    
    # Second pass: assign supervisors (self-reference, 40% of staff report to someone)
    for i, staff in enumerate(temp_staff):
        if random.random() > 0.6:  # 40% chance of having a supervisor
            # Pick a random staff member that joined earlier or at same time
            potential_supervisors = [
                s for j, s in enumerate(temp_staff) 
                if j != i and s['join_date'] <= staff['join_date']
            ]
            if potential_supervisors:
                staff['supervisor_id'] = random.choice(potential_supervisors)['staff_id']
    
    return temp_staff


def generate_product_hierarchy():
    """Generate product_hierarchy table with 30 rows."""
    global product_codes
    data = []
    
    categories_l1 = ['Electronics', 'Groceries', 'Clothing', 'Home & Garden', 'Sports']
    categories_l2 = {
        'Electronics': ['Computers', 'Phones', 'Accessories'],
        'Groceries': ['Produce', 'Dairy', 'Beverages'],
        'Clothing': ['Mens', 'Womens', 'Kids'],
        'Home & Garden': ['Furniture', 'Decor', 'Tools'],
        'Sports': ['Equipment', 'Apparel', 'Accessories']
    }
    
    for i in range(30):
        product_code = f"PRD{str(i+1).zfill(6)}"
        product_codes.append(product_code)
        
        cat_l1 = random.choice(categories_l1)
        cat_l2 = random.choice(categories_l2[cat_l1])
        
        unit_cost = Decimal(str(round(random.uniform(5, 500), 2)))
        unit_price = unit_cost * Decimal(str(round(random.uniform(1.2, 3.0), 2)))
        
        data.append({
            'product_code': product_code,
            'product_name': fake.word().capitalize() + ' ' + fake.word().capitalize(),
            'category_l1': cat_l1,
            'category_l2': cat_l2,
            'category_l3': fake.word().capitalize(),
            'unit_cost': round(unit_cost, 2),
            'unit_price': round(unit_price, 2),
            'supplier_id': f"SUP{str(random.randint(1, 20)).zfill(3)}",
            'minimum_stock': random.randint(10, 500),
            'is_perishable': cat_l1 == 'Groceries'
        })
    
    return data


def generate_inventory_movements(branch_codes, product_codes, branch_data):
    """Generate inventory_movements table with 50 rows."""
    global transaction_ids
    data = []
    
    transaction_types = ['IN', 'OUT', 'ADJ', 'RTN', 'EXP']
    
    # Create lookup for branch operation dates
    branch_op_dates = {b['branch_code']: datetime.strptime(b['operation_start_date'], '%Y-%m-%d') 
                       for b in branch_data}
    
    for i in range(500):
        movement_id = i + 1
        product_code = random.choice(product_codes)
        branch_code = random.choice(branch_codes)
        
        # transaction_date must be after branch operation_start_date
        op_start = branch_op_dates[branch_code]
        transaction_date = random_date(op_start + timedelta(days=1), END_DATE)
        
        # expiry_date only for perishable goods, must be after transaction_date
        expiry_date = None
        transaction_type = random.choice(transaction_types)
        if transaction_type == 'EXP' or (transaction_type == 'IN' and random.random() > 0.6):
            expiry_date = random_date(transaction_date + timedelta(days=1), END_DATE)
        
        data.append({
            'movement_id': movement_id,
            'product_code': product_code,
            'branch_code': branch_code,
            'transaction_type': transaction_type,
            'quantity': random.randint(1, 500),
            'transaction_date': transaction_date.strftime('%Y-%m-%d'),
            'batch_number': fake.bothify(text='BATCH-????-##'),
            'expiry_date': expiry_date.strftime('%Y-%m-%d') if expiry_date else None,
            'unit_cost_at_time': Decimal(str(round(random.uniform(5, 500), 2)))
        })
    
    return data


def generate_sales_transactions(branch_codes, staff_ids, branch_data):
    """Generate sales_transactions table with 1000 rows."""
    global transaction_ids
    data = []
    
    payment_methods = ['CASH', 'CARD', 'MOBILE', 'CHECK']
    
    # Create lookup for branch operation dates
    branch_op_dates = {b['branch_code']: datetime.strptime(b['operation_start_date'], '%Y-%m-%d') 
                       for b in branch_data}
    
    for i in range(1000):
        transaction_id = f"TXN{str(i+1).zfill(8)}"
        transaction_ids.append(transaction_id)
        
        # transaction_date must be after branch operation_start_date
        branch_code = random.choice(branch_codes)
        op_start = branch_op_dates[branch_code]
        transaction_date = datetime.combine(
            random_date(op_start + timedelta(days=1), END_DATE),
            fake.time_object()
        )
        
        total_amount = Decimal(str(round(random.uniform(50, 5000), 2)))
        discount_amount = total_amount * Decimal(str(round(random.uniform(0, 0.2), 2)))
        
        data.append({
            'transaction_id': transaction_id,
            'branch_code': branch_code,
            'transaction_date': transaction_date.strftime('%Y-%m-%d %H:%M:%S'),
            'staff_id': random.choice(staff_ids),
            'payment_method': random.choice(payment_methods),
            'total_amount': round(total_amount, 2),
            'discount_amount': round(discount_amount, 2),
            'loyalty_points_earned': random.randint(0, 500),
            'loyalty_points_redeemed': random.randint(0, 10),
            'customer_id': f"CUST{str(random.randint(1, 10000)).zfill(6)}"
        })
    
    return data


def generate_sales_line_items(transaction_ids, product_codes):
    """Generate sales_line_items table with 1000 rows."""
    data = []
    transaction_line_counts = {}  # Track line numbers per transaction
    
    # First, assign line items to transactions ensuring unique (transaction_id, line_number) pairs
    line_items_needed = 1000
    remaining_items = line_items_needed
    
    # Distribute line items across transactions
    for txn_id in transaction_ids:
        transaction_line_counts[txn_id] = 0
    
    # Assign line items randomly but ensure no duplicates
    items_assigned = 0
    attempt = 0
    max_attempts = 1000
    
    while items_assigned < 1000 and attempt < max_attempts:
        txn_id = random.choice(transaction_ids)
        line_num = transaction_line_counts[txn_id] + 1
        
        # Each transaction can have max 5 line items
        if line_num <= 5:
            unit_price = Decimal(str(round(random.uniform(10, 500), 2)))
            quantity = random.randint(1, 20)
            discount_percentage = Decimal(str(round(random.uniform(0, 20), 2)))
            total_line_amount = unit_price * quantity * (Decimal('100') - discount_percentage) / Decimal('100')
            
            data.append({
                'transaction_id': txn_id,
                'line_number': line_num,
                'product_code': random.choice(product_codes),
                'quantity': quantity,
                'unit_price_at_time': round(unit_price, 2),
                'discount_percentage': round(discount_percentage, 2),
                'total_line_amount': round(total_line_amount, 2)
            })
            
            transaction_line_counts[txn_id] += 1
            items_assigned += 1
        
        attempt += 1
    
    return data


def write_to_csv(data, filename):
    """Write data to CSV file."""
    if not data:
        return
    
    keys = data[0].keys()
    with open(filename, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        writer.writerows(data)
    print(f"✓ Generated {filename} with {len(data)} rows")


def load_csv_to_database(csv_filename, table_name, columns):
    """Load CSV data into PostgreSQL table."""
    try:
        conn = psycopg2.connect(
            host="localhost",
            database="xxx",
            user="xxx",
            password="xxx"
        )
        
        cursor = conn.cursor()
        
        # Read CSV and insert data
        with open(csv_filename, 'r') as f:
            reader = csv.DictReader(f)
            rows = []
            for row in reader:
                # Convert values to appropriate types
                values = []
                for col in columns:
                    val = row[col]
                    # Handle None/NULL values
                    if val == 'None' or val == '':
                        values.append(None)
                    elif col.endswith('_date') or col.endswith('_date_time') or 'date' in col:
                        values.append(val if val and val != 'None' else None)
                    else:
                        values.append(val)
                rows.append(tuple(values))
            
            if rows:
                placeholders = ','.join(['%s'] * len(columns))
                insert_query = f"INSERT INTO {table_name} ({','.join(columns)}) VALUES ({placeholders})"
                cursor.executemany(insert_query, rows)
                conn.commit()
                print(f"✓ Loaded {len(rows)} rows into {table_name}")
        
        cursor.close()
        conn.close()
        
    except (Exception, psycopg2.Error) as error:
        print(f"✗ Error loading {csv_filename} into {table_name}: {error}")


def clear_tables():
    """Clear all tables before loading new data."""
    try:
        conn = psycopg2.connect(
            host="localhost",
            database="",
            user="",
            password=""
        )
        
        cursor = conn.cursor()
        
        # Disable foreign key constraints temporarily
        cursor.execute("SET session_replication_role = REPLICA;")
        
        # Truncate tables
        tables = [
            'sales_line_items',
            'sales_transactions',
            'inventory_movements',
            'staff_records',
            'product_hierarchy',
            'branch_details'
        ]
        
        for table in tables:
            cursor.execute(f"TRUNCATE TABLE {table} CASCADE;")
            print(f"✓ Cleared {table}")
        
        # Re-enable foreign key constraints
        cursor.execute("SET session_replication_role = DEFAULT;")
        conn.commit()
        cursor.close()
        conn.close()
        
    except (Exception, psycopg2.Error) as error:
        print(f"✗ Error clearing tables: {error}")


def main():
    """Generate all mock data, write to CSV files, and load into database."""
    print("Generating mock data for retail database...\n")
    
    # Generate data in dependency order
    branch_data = generate_branch_details()
    write_to_csv(branch_data, 'branch_details.csv')
    
    staff_data = generate_staff_records(branch_codes)
    write_to_csv(staff_data, 'staff_records.csv')
    
    product_data = generate_product_hierarchy()
    write_to_csv(product_data, 'product_hierarchy.csv')
    
    inventory_data = generate_inventory_movements(branch_codes, product_codes, branch_data)
    write_to_csv(inventory_data, 'inventory_movements.csv')
    
    sales_txn_data = generate_sales_transactions(branch_codes, staff_ids, branch_data)
    write_to_csv(sales_txn_data, 'sales_transactions.csv')
    
    sales_line_data = generate_sales_line_items(transaction_ids, product_codes)
    write_to_csv(sales_line_data, 'sales_line_items.csv')
    
    print("\n✓ All mock data generated successfully!")
    print(f"\nGenerated tables:")
    print(f"  - branch_details: {len(branch_data)} rows")
    print(f"  - staff_records: {len(staff_data)} rows")
    print(f"  - product_hierarchy: {len(product_data)} rows")
    print(f"  - inventory_movements: {len(inventory_data)} rows")
    print(f"  - sales_transactions: {len(sales_txn_data)} rows")
    print(f"  - sales_line_items: {len(sales_line_data)} rows")
    
    # Load data into PostgreSQL database
    print("\n" + "="*50)
    print("Clearing existing data...\n")
    clear_tables()
    
    print("\n" + "="*50)
    print("Loading data into PostgreSQL database (tantest)...\n")
    
    load_csv_to_database('branch_details.csv', 'branch_details', 
                        ['branch_code', 'branch_name', 'region_id', 'operation_start_date', 
                         'is_active', 'max_capacity', 'last_renovation_date'])
    
    load_csv_to_database('staff_records.csv', 'staff_records',
                        ['staff_id', 'branch_code', 'join_date', 'role_code', 'base_salary',
                         'supervisor_id', 'resignation_date', 'performance_score'])
    
    load_csv_to_database('product_hierarchy.csv', 'product_hierarchy',
                        ['product_code', 'product_name', 'category_l1', 'category_l2', 'category_l3',
                         'unit_cost', 'unit_price', 'supplier_id', 'minimum_stock', 'is_perishable'])
    
    load_csv_to_database('inventory_movements.csv', 'inventory_movements',
                        ['movement_id', 'product_code', 'branch_code', 'transaction_type', 'quantity',
                         'transaction_date', 'batch_number', 'expiry_date', 'unit_cost_at_time'])
    
    load_csv_to_database('sales_transactions.csv', 'sales_transactions',
                        ['transaction_id', 'branch_code', 'transaction_date', 'staff_id', 'payment_method',
                         'total_amount', 'discount_amount', 'loyalty_points_earned', 'loyalty_points_redeemed',
                         'customer_id'])
    
    load_csv_to_database('sales_line_items.csv', 'sales_line_items',
                        ['transaction_id', 'line_number', 'product_code', 'quantity', 'unit_price_at_time',
                         'discount_percentage', 'total_line_amount'])
    
    print("\n" + "="*50)
    print("✓ Database load complete!")


if __name__ == '__main__':
    main()
