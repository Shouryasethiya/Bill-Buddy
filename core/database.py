import sqlite3
import datetime
from core.firm_manager import FirmManager

class Database:
    def __init__(self, firm_name):
        self.firm_name = firm_name
        self.db_path = FirmManager.get_firm_db_path(firm_name)
        self._init_db()

    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _init_db(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # ── 1. BASE TABLE DEFINITIONS ──
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS buyers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    city TEXT,
                    gstin TEXT,
                    address TEXT,
                    mobile TEXT
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS brokers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    mobile TEXT,
                    role TEXT NOT NULL,
                    category TEXT,
                    balance REAL DEFAULT 0,
                    UNIQUE(name, mobile)
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS brands (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS items_master (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    brand_name TEXT,
                    hsn_code TEXT,
                    bag_capacity REAL
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS stock (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    item TEXT UNIQUE NOT NULL,
                    hsn_code TEXT,
                    qty INTEGER DEFAULT 0,
                    weight REAL DEFAULT 0.0,
                    avg_rate REAL DEFAULT 0.0
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS purchases (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL,
                    party TEXT NOT NULL,
                    city TEXT,
                    truck TEXT,
                    item TEXT NOT NULL,
                    qty INTEGER,
                    weight REAL,
                    rate REAL,
                    discount REAL DEFAULT 0.0,
                    quality_claim REAL DEFAULT 0.0,
                    transport_charge REAL DEFAULT 0.0,
                    transporter TEXT,
                    amount REAL,
                    payment_status TEXT DEFAULT 'Pending'
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS sales (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    bill_no TEXT UNIQUE NOT NULL,
                    bill_date TEXT NOT NULL,
                    deal_date TEXT NOT NULL,
                    party TEXT NOT NULL,
                    city TEXT,
                    truck TEXT,
                    item TEXT NOT NULL,
                    brand_name TEXT,
                    hsn_code TEXT,
                    qty INTEGER,
                    capacity INTEGER,
                    weight REAL,
                    rate REAL,
                    discount REAL DEFAULT 0.0,
                    cgst_pct REAL DEFAULT 0.0,
                    sgst_pct REAL DEFAULT 0.0,
                    insurance_charge REAL DEFAULT 0.0,
                    transport_charge REAL DEFAULT 0.0,
                    freight_advance REAL DEFAULT 0.0,
                    transporter TEXT,
                    driver TEXT,
                    driver_mobile TEXT,
                    dl_no TEXT,
                    broker TEXT,
                    broker_mobile TEXT,
                    amount REAL,
                    items_json TEXT,
                    payment_status TEXT DEFAULT 'Pending'
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS custom_fields_meta (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    table_name TEXT NOT NULL,
                    column_name TEXT NOT NULL,
                    data_type TEXT NOT NULL
                )
            ''')

            # ── 2. SCHEMA DRIFT MIGRATION PIPELINE ──
            self._ensure_column(cursor, "buyers", "address", "TEXT")
            self._ensure_column(cursor, "buyers", "mobile", "TEXT")
            self._ensure_column(cursor, "brokers", "category", "TEXT")
            self._ensure_column(cursor, "brokers", "mobile", "TEXT")
            self._ensure_column(cursor, "sales", "payment_status", "TEXT DEFAULT 'Pending'")
            self._ensure_column(cursor, "sales", "driver_mobile", "TEXT")
            self._ensure_column(cursor, "sales", "broker_mobile", "TEXT")
            self._ensure_column(cursor, "purchases", "payment_status", "TEXT DEFAULT 'Pending'")
            self._ensure_column(cursor, "items_master", "bag_capacity", "REAL")
            self._ensure_column(cursor, "items_master", "brand_name", "TEXT")
            self._ensure_column(cursor, "sales", "deal_date", "TEXT NOT NULL DEFAULT ''")
            
            v4_sales_cols = {
                "brand_name": "TEXT", "cgst_pct": "REAL DEFAULT 0.0", "sgst_pct": "REAL DEFAULT 0.0",
                "insurance_charge": "REAL DEFAULT 0.0", "freight_advance": "REAL DEFAULT 0.0", "dl_no": "TEXT",
                "transport_charges": "REAL DEFAULT 0.0", "extra_no": "TEXT", "buyer_gstin": "TEXT", "freight_rs": "REAL DEFAULT 0.0",
                "items_json": "TEXT"
            }
            for col, d_type in v4_sales_cols.items():
                self._ensure_column(cursor, "sales", col, d_type)
            
            conn.commit()

    def _ensure_column(self, cursor, table, column, data_type):
        cursor.execute(f"PRAGMA table_info({table})")
        existing_cols = [col[1] for col in cursor.fetchall()]
        if column not in existing_cols:
            cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {data_type}")

    # ── 3. POLYMORPHIC GENERIC DELETION METHOD ──
    def delete_by_record_id(self, *args):
        if len(args) == 2:
            table_name, record_id = args
        elif len(args) == 1:
            table_name = "sales"
            record_id = args[0]
        else:
            raise TypeError("delete_by_record_id() takes exactly 1 or 2 positional arguments")

        valid_tables = {"sales", "purchases", "buyers", "brokers", "items_master", "stock", "brands"}
        normalized_table = str(table_name).lower()
        
        if normalized_table not in valid_tables:
            raise ValueError(f"Unauthorized or invalid table name access: {table_name}")

        with self.get_connection() as conn:
            conn.execute(f"DELETE FROM {normalized_table} WHERE id = ?", (record_id,))
            conn.commit()

    # ── 4. STOCK & INVENTORY MODULES ──
    def get_stock_items(self):
        with self.get_connection() as conn:
            return [row['item'] for row in conn.execute("SELECT item FROM stock").fetchall()]
            
    def get_stock_data(self):
        with self.get_connection() as conn:
            return [dict(row) for row in conn.execute("SELECT * FROM stock ORDER BY id ASC").fetchall()]

    def get_items_master(self):
        with self.get_connection() as conn:
            return [dict(row) for row in conn.execute("SELECT id, name, brand_name, hsn_code, bag_capacity FROM items_master").fetchall()]

    def add_item_master(self, name, brand_name, hsn_code, bag_capacity):
        with self.get_connection() as conn:
            conn.execute("INSERT OR IGNORE INTO items_master (name, brand_name, hsn_code, bag_capacity) VALUES (?, ?, ?, ?)", (name, brand_name, hsn_code, bag_capacity))
            conn.commit()

    def delete_item_master(self, item_id):
        self.delete_by_record_id("items_master", item_id)

    # ── 5. BRAND SELECTION ──
    def get_brands(self):
        with self.get_connection() as conn:
            return [row['name'] for row in conn.execute("SELECT name FROM brands").fetchall()]

    def add_brand(self, name):
        with self.get_connection() as conn:
            conn.execute("INSERT OR IGNORE INTO brands (name) VALUES (?)", (name,))
            conn.commit()

    # ── 6. BUYERS / CUSTOMER RELATIONSHIPS ──
    def get_buyers(self):
        with self.get_connection() as conn:
            return [row['name'] for row in conn.execute("SELECT name FROM buyers ORDER BY name ASC").fetchall()]

    def get_all_buyers_data(self):
        with self.get_connection() as conn:
            return [dict(row) for row in conn.execute("SELECT * FROM buyers ORDER BY id DESC").fetchall()]

    def get_buyer_details(self, name):
        with self.get_connection() as conn:
            row = conn.execute("SELECT name, city, gstin, address, mobile FROM buyers WHERE name = ?", (name,)).fetchone()
            return dict(row) if row else None

    def update_buyer_details(self, name, city, gstin, address, mobile):
        with self.get_connection() as conn:
            conn.execute("UPDATE buyers SET city=?, gstin=?, address=?, mobile=? WHERE name=?", (city, gstin, address, mobile, name))
            conn.commit()

    def delete_buyer(self, buyer_id):
        self.delete_by_record_id("buyers", buyer_id)

    # ── 7. BROKER METRICS ──
    def get_brokers(self):
        with self.get_connection() as conn:
            return [row['name'] for row in conn.execute("SELECT name FROM brokers WHERE role='Selling' ORDER BY name ASC").fetchall()]

    def get_all_brokers_data(self):
        with self.get_connection() as conn:
            return [dict(row) for row in conn.execute("SELECT * FROM brokers ORDER BY id DESC").fetchall()]

    def get_all_brokers_from_sales(self):
        with self.get_connection() as conn:
            rows = conn.execute("SELECT DISTINCT broker FROM sales WHERE broker IS NOT NULL AND broker != '' ORDER BY broker ASC").fetchall()
            return [row['broker'] for row in rows]

    def delete_broker(self, broker_id):
        self.delete_by_record_id("brokers", broker_id)

    # ── 8. TRANSACTION ENGINE REGISTRATION ──
    def add_sale_atomic(self, sale_data, start_number=1):
        with self.get_connection() as conn:
            conn.execute("BEGIN EXCLUSIVE")
            cursor = conn.cursor()

            cursor.execute("PRAGMA table_info(sales)")
            valid_columns = {row[1] for row in cursor.fetchall()}
            clean_sale_data = {k: v for k, v in sale_data.items() if k in valid_columns}
            
            if not clean_sale_data:
                raise ValueError("No valid fields provided for sale serialization.")

            cursor.execute("SELECT MAX(CAST(bill_no AS INTEGER)) FROM sales WHERE CAST(bill_no AS INTEGER) > 0")
            row = cursor.fetchone()
            max_val = row[0] if row[0] is not None else 0

            bill_no = str(max_val + 1) if max_val > 0 else str(start_number)
            clean_sale_data['bill_no'] = bill_no

            if 'party' in clean_sale_data:
                cursor.execute("INSERT OR IGNORE INTO buyers (name, city, gstin) VALUES (?, ?, ?)",
                               (clean_sale_data.get('party'), clean_sale_data.get('city'), clean_sale_data.get('buyer_gstin', '')))

            if clean_sale_data.get('broker'):
                cursor.execute("INSERT OR IGNORE INTO brokers (name, mobile, role) VALUES (?, ?, 'Selling')",
                               (clean_sale_data.get('broker'), clean_sale_data.get('broker_mobile', '')))

            columns = ', '.join(clean_sale_data.keys())
            placeholders = ', '.join('?' * len(clean_sale_data))
            
            cursor.execute(f"INSERT INTO sales ({columns}) VALUES ({placeholders})", tuple(clean_sale_data.values()))
            conn.commit()
            return bill_no

    def get_continuous_bill_serial(self, start_number=1):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT MAX(CAST(bill_no AS INTEGER)) FROM sales WHERE CAST(bill_no AS INTEGER) > 0")
            row = cursor.fetchone()
            max_val = row[0] if row[0] is not None else 0
            return max(max_val + 1, start_number)

    def get_sales_data(self):
        with self.get_connection() as conn:
            return [dict(row) for row in conn.execute("SELECT * FROM sales ORDER BY id DESC").fetchall()]

    def get_purchases_data(self):
        with self.get_connection() as conn:
            return [dict(row) for row in conn.execute("SELECT * FROM purchases ORDER BY id DESC").fetchall()]