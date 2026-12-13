import sqlite3

def connect():
    return sqlite3.connect("supermarket.db")

def create_table():

    conn = connect()
    cur = conn.cursor()

    # USERS TABLE

    cur.execute('''
    CREATE TABLE IF NOT EXISTS users(

        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        password TEXT
    )
    ''')

    # PRODUCTS TABLE

    cur.execute('''
    CREATE TABLE IF NOT EXISTS products(

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        name TEXT,
        pack_size REAL,
        unit TEXT,

        quantity INTEGER,

        selling_price REAL,
        cost_price REAL,

        demand INTEGER DEFAULT 0,
        supply INTEGER DEFAULT 0,

        expiry TEXT
    )
    ''')

    # SOLD PRODUCTS TABLE

    cur.execute('''
    CREATE TABLE IF NOT EXISTS sold_products(

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        product_name TEXT,
        pack_size REAL,
        unit TEXT,

        sold_qty INTEGER,

        selling_price REAL,
        cost_price REAL,

        total_profit REAL,

        season TEXT,
        festival TEXT,

        sold_date TEXT
    )
    ''')

    # DEFAULT ADMIN

    cur.execute(
        "SELECT * FROM users WHERE username='admin'"
    )

    user = cur.fetchone()

    if not user:

        cur.execute(
            '''
            INSERT INTO users(username,password)

            VALUES('admin','admin123')
            '''
        )

    conn.commit()
    conn.close()