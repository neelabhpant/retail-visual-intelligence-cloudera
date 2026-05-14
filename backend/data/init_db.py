import duckdb
from pathlib import Path

DB_PATH = Path(__file__).parent / "store.duckdb"


def get_connection(db_path: str = None) -> duckdb.DuckDBPyConnection:
    return duckdb.connect(str(db_path or DB_PATH))


def init_db(db_path: str = None) -> duckdb.DuckDBPyConnection:
    conn = get_connection(db_path)

    conn.execute("DROP TABLE IF EXISTS zone_performance")
    conn.execute("DROP TABLE IF EXISTS incidents")
    conn.execute("DROP TABLE IF EXISTS pos_transactions")
    conn.execute("DROP TABLE IF EXISTS inventory")
    conn.execute("DROP TABLE IF EXISTS associates")
    conn.execute("DROP TABLE IF EXISTS zones")

    conn.execute("""
        CREATE TABLE zones (
            zone_id VARCHAR PRIMARY KEY,
            zone_label VARCHAR,
            department VARCHAR,
            avg_daily_traffic INTEGER,
            avg_dwell_seconds FLOAT,
            conversion_rate FLOAT,
            revenue_per_sqft FLOAT
        )
    """)

    conn.execute("""
        INSERT INTO zones VALUES
        ('zone_a', 'Checkout Counter', 'Front End', 780, 95, 0.92, 210.50),
        ('zone_b', 'Main Aisle', 'General', 620, 28, 0.35, 85.30),
        ('zone_c', 'Product Shelves', 'Merchandise', 540, 42, 0.41, 125.60),
        ('zone_product', 'Product Aisle', 'Merchandise', 480, 35, 0.38, 95.40),
        ('zone_checkout', 'Checkout Counter', 'Front End', 780, 90, 0.92, 210.50),
        ('zone_exit', 'Store Exit', 'Exit', 780, 5, 0.0, 0.0),
        ('zone_cooler', 'Beverage Cooler', 'Beverages', 420, 18, 0.52, 145.80)
    """)

    conn.execute("""
        CREATE TABLE inventory (
            sku VARCHAR,
            product_name VARCHAR,
            zone_id VARCHAR,
            shelf_position VARCHAR,
            current_stock INTEGER,
            min_stock_threshold INTEGER,
            backroom_stock INTEGER,
            price FLOAT,
            margin_pct FLOAT,
            units_sold_7d INTEGER,
            last_restocked TIMESTAMP,
            shrink_rate FLOAT DEFAULT 0,
            avg_weekly_shrink_units FLOAT DEFAULT 0
        )
    """)

    conn.execute("""
        INSERT INTO inventory VALUES
        ('CHK-001', 'Marlboro Red Kings', 'zone_a', 'Behind Counter', 8, 5, 40, 12.49, 0.18, 95, '2026-02-21 06:00:00', 0.01, 0.9),
        ('CHK-002', 'Powerball Tickets', 'zone_a', 'Lottery Display', 200, 50, 0, 2.00, 0.35, 310, '2026-02-20 08:00:00', 0.0, 0.0),
        ('CHK-003', '5-Hour Energy', 'zone_a', 'Counter Display', 0, 6, 0, 3.99, 0.52, 42, '2026-02-18 10:00:00', 0.05, 2.1),
        ('CHK-004', 'Bic Lighters 2-Pack', 'zone_a', 'Counter Rack', 3, 8, 24, 4.29, 0.58, 28, '2026-02-19 14:00:00', 0.08, 2.2),
        ('CHK-005', 'Altoids Peppermint', 'zone_a', 'Counter Display', 11, 4, 18, 2.99, 0.55, 15, '2026-02-20 06:00:00', 0.03, 0.5),
        ('CHK-006', 'Phone Charger USB-C', 'zone_a', 'Hanging Rack', 1, 3, 0, 14.99, 0.62, 8, '2026-02-17 09:00:00', 0.06, 0.5),

        ('AIS-001', 'Doritos Nacho Cheese', 'zone_b', 'Endcap A', 14, 6, 30, 4.49, 0.42, 35, '2026-02-21 06:00:00', 0.02, 0.7),
        ('AIS-002', 'Coca-Cola 20oz', 'zone_b', 'Cooler Door 1', 22, 10, 48, 2.49, 0.48, 68, '2026-02-21 06:00:00', 0.01, 0.7),
        ('AIS-003', 'Red Bull 12oz', 'zone_b', 'Cooler Door 2', 0, 8, 0, 3.99, 0.44, 52, '2026-02-19 07:00:00', 0.04, 2.1),
        ('AIS-004', 'Snickers Bar', 'zone_b', 'Candy Rack', 9, 6, 36, 1.99, 0.50, 41, '2026-02-20 14:00:00', 0.06, 2.5),
        ('AIS-005', 'Jack Links Beef Jerky', 'zone_b', 'Clip Strip', 2, 4, 0, 7.99, 0.46, 18, '2026-02-18 11:00:00', 0.09, 1.6),
        ('AIS-006', 'Monster Energy 16oz', 'zone_b', 'Cooler Door 2', 5, 8, 24, 3.49, 0.43, 45, '2026-02-20 06:00:00', 0.03, 1.4),

        ('SHL-001', 'Budweiser 6-Pack', 'zone_c', 'Beer Cooler A', 6, 8, 24, 9.99, 0.28, 32, '2026-02-20 06:00:00', 0.02, 0.6),
        ('SHL-002', 'White Claw Variety 12pk', 'zone_c', 'Beer Cooler B', 0, 4, 0, 19.99, 0.32, 22, '2026-02-18 08:00:00', 0.01, 0.2),
        ('SHL-003', 'Tide Pods 16ct', 'zone_c', 'Household Aisle', 4, 3, 12, 12.99, 0.35, 7, '2026-02-19 10:00:00', 0.07, 0.5),
        ('SHL-004', 'Gatorade 28oz', 'zone_c', 'Sports Drink Shelf', 18, 8, 36, 2.49, 0.45, 28, '2026-02-21 06:00:00', 0.02, 0.6),
        ('SHL-005', 'Modelo Especial 6-Pack', 'zone_c', 'Beer Cooler A', 3, 6, 12, 11.49, 0.30, 19, '2026-02-20 14:00:00', 0.03, 0.6),
        ('SHL-006', 'Takis Fuego', 'zone_c', 'Snack Shelf', 0, 5, 0, 3.29, 0.48, 33, '2026-02-17 12:00:00', 0.10, 3.3),
        ('SHL-007', 'Celsius Energy Drink', 'zone_c', 'Cooler Door 3', 1, 4, 0, 2.99, 0.47, 26, '2026-02-19 08:00:00', 0.04, 1.0)
    """)

    conn.execute("""
        INSERT INTO inventory VALUES
        ('PRD-001', 'Slim Jim Giant', 'zone_product', 'Snack Rack A', 18, 8, 24, 2.49, 0.55, 42, '2026-02-21 06:00:00', 0.12, 5.0),
        ('PRD-002', 'Tide Pods Travel 3ct', 'zone_product', 'Household Shelf', 6, 4, 12, 4.99, 0.42, 14, '2026-02-20 08:00:00', 0.08, 1.1),
        ('PRD-003', 'Energizer AA 4-Pack', 'zone_product', 'Electronics Peg', 4, 3, 8, 7.99, 0.48, 11, '2026-02-19 10:00:00', 0.14, 1.5),
        ('PRD-004', 'Advil Travel 10ct', 'zone_product', 'Health Shelf', 8, 5, 16, 5.49, 0.52, 18, '2026-02-20 14:00:00', 0.09, 1.6),
        ('PRD-005', 'Carmex Lip Balm', 'zone_product', 'Health Shelf', 12, 6, 20, 3.29, 0.58, 22, '2026-02-21 06:00:00', 0.11, 2.4),
        ('PRD-006', 'Hot Cheetos 8oz', 'zone_product', 'Snack Rack A', 10, 6, 30, 4.29, 0.44, 38, '2026-02-21 06:00:00', 0.07, 2.7),
        ('PRD-007', 'Chapstick 3-Pack', 'zone_product', 'Health Shelf', 5, 4, 10, 6.99, 0.50, 9, '2026-02-19 08:00:00', 0.13, 1.2),
        ('PRD-008', 'Duracell 9V 2-Pack', 'zone_product', 'Electronics Peg', 3, 3, 6, 12.49, 0.45, 6, '2026-02-18 10:00:00', 0.10, 0.6),
        ('PRD-009', 'Trolli Sour Worms', 'zone_product', 'Candy Rack B', 20, 8, 36, 2.99, 0.52, 28, '2026-02-20 06:00:00', 0.05, 1.4),
        ('PRD-010', 'Axe Body Spray', 'zone_product', 'Personal Care', 4, 3, 0, 6.99, 0.46, 7, '2026-02-17 12:00:00', 0.18, 1.3)
    """)

    # Cooler / Beverage inventory for product recognition scenario
    conn.execute("""
        INSERT INTO inventory VALUES
        ('CLR-001', 'Coca-Cola Classic 12oz', 'zone_cooler', 'Cooler Door 1', 18, 6, 48, 2.49, 0.48, 72, '2026-02-21 06:00:00', 0.01, 0.7),
        ('CLR-002', 'Dasani Water 16.9oz', 'zone_cooler', 'Cooler Door 1', 24, 8, 60, 1.99, 0.55, 85, '2026-02-21 06:00:00', 0.01, 0.9),
        ('CLR-003', 'Minute Maid Orange Juice 12oz', 'zone_cooler', 'Cooler Door 2', 0, 6, 0, 2.99, 0.42, 38, '2026-02-18 10:00:00', 0.03, 1.1),
        ('CLR-004', 'Pepsi 20oz', 'zone_cooler', 'Cooler Door 1', 12, 6, 36, 2.49, 0.47, 55, '2026-02-21 06:00:00', 0.02, 1.1),
        ('CLR-005', 'Red Bull 8.4oz', 'zone_cooler', 'Cooler Door 2', 3, 8, 0, 3.99, 0.44, 48, '2026-02-19 07:00:00', 0.04, 1.9),
        ('CLR-006', 'Tropicana Apple Juice 15.2oz', 'zone_cooler', 'Cooler Door 2', 8, 4, 16, 2.79, 0.40, 22, '2026-02-20 08:00:00', 0.02, 0.4),
        ('CLR-007', 'Monster Energy 16oz', 'zone_cooler', 'Cooler Door 3', 6, 6, 24, 3.49, 0.43, 42, '2026-02-20 14:00:00', 0.03, 1.3),
        ('CLR-008', 'Gatorade Fruit Punch 28oz', 'zone_cooler', 'Cooler Door 3', 10, 4, 20, 2.49, 0.45, 28, '2026-02-21 06:00:00', 0.02, 0.6)
    """)

    conn.execute("""
        CREATE TABLE associates (
            associate_id VARCHAR PRIMARY KEY,
            name VARCHAR,
            current_zone VARCHAR,
            role VARCHAR,
            shift_start TIMESTAMP,
            shift_end TIMESTAMP,
            specialty_department VARCHAR,
            current_task VARCHAR,
            avg_customer_rating FLOAT
        )
    """)

    conn.execute("""
        INSERT INTO associates VALUES
        ('A101', 'Maria Chen', 'zone_a', 'Cashier', '2026-02-21 06:00:00', '2026-02-21 14:00:00', 'Front End', 'with_customer', 4.8),
        ('A102', 'James Wilson', 'zone_b', 'Stock Clerk', '2026-02-21 06:00:00', '2026-02-21 14:00:00', 'General', 'restocking', 4.3),
        ('A103', 'Priya Patel', 'zone_c', 'Shift Lead', '2026-02-21 08:00:00', '2026-02-21 16:00:00', 'General', 'available', 4.9),
        ('A104', 'David Kim', 'zone_a', 'Cashier', '2026-02-21 10:00:00', '2026-02-21 18:00:00', 'Front End', 'break', 4.6)
    """)

    conn.execute("""
        CREATE TABLE pos_transactions (
            transaction_id VARCHAR,
            timestamp TIMESTAMP,
            zone_id VARCHAR,
            sku VARCHAR,
            quantity INTEGER,
            total_amount FLOAT,
            payment_method VARCHAR
        )
    """)

    conn.execute("""
        INSERT INTO pos_transactions VALUES
        ('TXN-001', '2026-02-21 07:12:00', 'zone_a', 'CHK-001', 1, 12.49, 'cash'),
        ('TXN-002', '2026-02-21 07:12:00', 'zone_b', 'AIS-002', 2, 4.98, 'cash'),
        ('TXN-003', '2026-02-21 07:35:00', 'zone_c', 'SHL-001', 1, 9.99, 'debit'),
        ('TXN-004', '2026-02-21 07:50:00', 'zone_a', 'CHK-002', 5, 10.00, 'cash'),
        ('TXN-005', '2026-02-21 08:05:00', 'zone_b', 'AIS-001', 1, 4.49, 'credit'),
        ('TXN-006', '2026-02-21 08:05:00', 'zone_b', 'AIS-003', 2, 7.98, 'credit'),
        ('TXN-007', '2026-02-21 08:22:00', 'zone_c', 'SHL-006', 3, 9.87, 'debit'),
        ('TXN-008', '2026-02-21 08:41:00', 'zone_a', 'CHK-003', 1, 3.99, 'cash'),
        ('TXN-009', '2026-02-21 09:10:00', 'zone_c', 'SHL-005', 1, 11.49, 'credit'),
        ('TXN-010', '2026-02-21 09:28:00', 'zone_b', 'AIS-006', 1, 3.49, 'debit'),
        ('TXN-011', '2026-02-21 09:45:00', 'zone_c', 'SHL-004', 2, 4.98, 'cash'),
        ('TXN-012', '2026-02-21 10:02:00', 'zone_a', 'CHK-004', 1, 4.29, 'cash')
    """)

    conn.execute("""
        CREATE TABLE zone_performance (
            zone_id VARCHAR,
            date DATE,
            hour INTEGER,
            visitor_count INTEGER,
            avg_dwell_seconds FLOAT,
            transactions INTEGER,
            revenue FLOAT,
            conversion_rate FLOAT
        )
    """)

    hours = range(6, 23)
    rows = []
    for day_offset in range(7):
        date = f"2026-02-{15 + day_offset:02d}"
        for zone_id, base_visitors, base_dwell, base_txns, base_rev, base_conv in [
            ("zone_a", 50, 90, 42, 180.0, 0.91),
            ("zone_b", 38, 26, 14, 65.0, 0.34),
            ("zone_c", 32, 40, 12, 95.0, 0.40),
        ]:
            for hour in hours:
                import random
                random.seed(hash((zone_id, date, hour)))
                peak = 1.6 if 7 <= hour <= 9 or 16 <= hour <= 19 else 1.0
                v = int(base_visitors * peak * random.uniform(0.7, 1.3))
                d = round(base_dwell * random.uniform(0.8, 1.2), 1)
                t = int(base_txns * peak * random.uniform(0.6, 1.4) / len(hours))
                r = round(base_rev * peak * random.uniform(0.6, 1.4) / len(hours), 2)
                c = round(base_conv * random.uniform(0.85, 1.15), 2)
                rows.append(f"('{zone_id}', '{date}', {hour}, {v}, {d}, {t}, {r}, {c})")

    conn.execute(f"""
        INSERT INTO zone_performance VALUES {', '.join(rows)}
    """)

    conn.execute("""
        CREATE TABLE incidents (
            incident_id VARCHAR PRIMARY KEY,
            timestamp TIMESTAMP,
            zone_id VARCHAR,
            incident_type VARCHAR,
            description VARCHAR,
            resolution VARCHAR,
            resolution_time_seconds INTEGER
        )
    """)

    conn.execute("""
        INSERT INTO incidents VALUES
        ('INC-001', '2026-02-19 14:22:00', 'zone_b', 'long_dwell_no_assist', 'Customer browsing aisle 3+ min with no associate nearby', 'James dispatched, customer purchased Red Bull and jerky', 180),
        ('INC-002', '2026-02-19 16:05:00', 'zone_c', 'stockout_detected', 'White Claw Variety 12pk empty shelf, customer left', 'Backroom check — zero stock, reorder placed', 420),
        ('INC-003', '2026-02-20 08:30:00', 'zone_a', 'queue_buildup', '4 customers in checkout line, only 1 register open', 'David called from break to open register 2', 240),
        ('INC-004', '2026-02-20 11:15:00', 'zone_c', 'long_dwell_no_assist', 'Customer looking at beer cooler for 2+ min, appeared confused', 'Priya assisted, customer bought Modelo 6-pack', 150),
        ('INC-005', '2026-02-20 17:40:00', 'zone_b', 'stockout_detected', 'Red Bull shelf empty during rush hour', 'No backroom stock available, vendor delivery scheduled next day', 0),
        ('INC-006', '2026-02-21 07:10:00', 'zone_c', 'stockout_detected', 'Takis Fuego empty for 4th day, multiple customers asking', 'Reorder escalated to distributor', 0),
        ('INC-S01', '2026-02-17 15:30:00', 'zone_product', 'suspicious_behavior', 'Person loitering near snack rack, posture change detected, exited without checkout', 'Associate approached, subject left store', 120),
        ('INC-S02', '2026-02-18 11:45:00', 'zone_product', 'suspicious_behavior', 'Two subjects browsing health shelf for 4+ min, crouching observed', 'Associate greeted, one subject purchased Advil', 90),
        ('INC-S03', '2026-02-18 20:15:00', 'zone_product', 'suspicious_behavior', 'Subject concealed item near electronics peg, moved to exit', 'Shift lead intercepted at door with service offer, item recovered', 180),
        ('INC-S04', '2026-02-19 16:30:00', 'zone_product', 'suspicious_behavior', 'Extended dwell at candy rack, posture change, bypassed checkout', 'Reviewed on camera, Slim Jim shortage confirmed on count', 0),
        ('INC-S05', '2026-02-20 14:10:00', 'zone_product', 'suspicious_behavior', 'Subject lingering near personal care, concealment motion detected', 'Associate performed customer-service approach, subject left without purchase', 60),
        ('INC-S06', '2026-02-20 19:45:00', 'zone_product', 'suspicious_behavior', 'Repeat pattern: snack rack browse, crouch, exit bypass', 'No associate available, logged for review', 0)
    """)

    conn.commit()
    print(f"Database initialized at {db_path or DB_PATH}")

    for table in ["zones", "inventory", "associates", "pos_transactions", "zone_performance", "incidents"]:
        count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"  {table}: {count} rows")

    return conn


if __name__ == "__main__":
    init_db()
