from flask import Flask, render_template
from flask import request, redirect, session

import sqlite3
import os

import matplotlib
matplotlib.use('Agg')

import matplotlib.pyplot as plt

from datetime import date

from database import create_table

app = Flask(__name__)

app.secret_key = "smartmart"

create_table()

# ---------------- LOGIN ----------------

@app.route('/', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        username = request.form['username']
        password = request.form['password']

        conn = sqlite3.connect("supermarket.db")
        cur = conn.cursor()

        cur.execute(
            '''
            SELECT * FROM users
            WHERE username=? AND password=?
            ''',
            (username, password)
        )

        user = cur.fetchone()

        conn.close()

        if user:

            session['user'] = username

            return redirect('/dashboard')

    return render_template('login.html')

# ---------------- DASHBOARD ----------------

@app.route('/dashboard')
def dashboard():

    conn = sqlite3.connect("supermarket.db")
    cur = conn.cursor()

    today = str(date.today())

    # TOTAL PRODUCTS (NON-EXPIRED ONLY)

    cur.execute(
        '''
        SELECT COUNT(*)
        FROM products
        WHERE expiry >= ?
        ''',
        (today,)
    )

    total_products = cur.fetchone()[0]

    # LOW STOCK (NON-EXPIRED ONLY)

    cur.execute(
        '''
        SELECT COUNT(*)
        FROM products
        WHERE quantity <= 5
        AND expiry >= ?
        ''',
        (today,)
    )

    low_stock = cur.fetchone()[0]

    # SOLD OUT (NON-EXPIRED ONLY)

    cur.execute(
        '''
        SELECT COUNT(*)
        FROM products
        WHERE quantity = 0
        AND expiry >= ?
        ''',
        (today,)
    )

    sold_out = cur.fetchone()[0]

    cur.execute(
        '''
        SELECT SUM(total_profit)

        FROM sold_products

        WHERE total_profit > 0
        '''
    )

    profit = cur.fetchone()[0]

    if profit is None:
        profit = 0

    cur.execute(
        '''
        SELECT SUM(total_profit)

        FROM sold_products

        WHERE total_profit < 0
        '''
    )

    loss = cur.fetchone()[0]

    if loss is None:
        loss = 0

    loss = abs(loss)

    conn.close()

    return render_template(
        'dashboard.html',
        total_products=total_products,
        low_stock=low_stock,
        sold_out=sold_out,
        profit=profit,
        loss=loss
    )

# ---------------- PRODUCTS ----------------

@app.route('/products')
def products():

    conn = sqlite3.connect("supermarket.db")
    cur = conn.cursor()

    cur.execute("SELECT * FROM products")

    data = cur.fetchall()

    conn.close()

    today = str(date.today())

    return render_template(
        'products.html',
        data=data,
        today=today
    )
# ---------------- ADD PRODUCT ----------------

@app.route('/add', methods=['POST'])
def add_product():

    name = request.form['name']

    pack_size = float(request.form['pack_size'])

    unit = request.form['unit']

    quantity = int(request.form['quantity'])

    selling_price = float(request.form['selling_price'])

    cost_price = float(request.form['cost_price'])

    demand = int(request.form['demand'])

    supply = int(request.form['supply'])

    expiry = request.form['expiry']

    # -------- VALIDATIONS --------

    if pack_size <= 0:
        return "Pack size must be greater than 0"

    if quantity <= 0:
        return "Quantity must be greater than 0"

    if quantity > 10000:
        return "Quantity cannot exceed 10000"

    if selling_price <= 0:
        return "Selling price must be greater than 0"

    if cost_price <= 0:
        return "Cost price must be greater than 0"

    if demand <= 0:
        return "Demand must be greater than 0"

    if supply <= 0:
        return "Supply must be greater than 0"

    # -------- DATABASE --------

    conn = sqlite3.connect("supermarket.db")
    cur = conn.cursor()

    cur.execute(
        '''
        INSERT INTO products(

            name,
            pack_size,
            unit,
            quantity,
            selling_price,
            cost_price,
            demand,
            supply,
            expiry

        )

        VALUES(?,?,?,?,?,?,?,?,?)
        ''',
        (
            name,
            pack_size,
            unit,
            quantity,
            selling_price,
            cost_price,
            demand,
            supply,
            expiry
        )
    )

    conn.commit()
    conn.close()

    return redirect('/products')

# ---------------- SELL PAGE ----------------
@app.route('/sell')
def sell():

    conn = sqlite3.connect("supermarket.db")
    cur = conn.cursor()

    today = str(date.today())

    # SHOW ONLY NON-EXPIRED PRODUCTS

    cur.execute(
        '''
        SELECT * FROM products
        WHERE expiry >= ?
        ''',
        (today,)
    )

    products = cur.fetchall()

    conn.close()

    return render_template(
        'sell.html',
        products=products,
        today=today
    )

# ---------------- SELL PRODUCT ----------------

@app.route('/sell_product/<int:id>', methods=['POST'])
def sell_product(id):

    sold_qty = int(request.form['sold_qty'])
    if sold_qty <= 0:
        return "Sold quantity must be greater than 0"
    season = request.form['season']

    festival = request.form['festival']

    conn = sqlite3.connect("supermarket.db")
    cur = conn.cursor()

    cur.execute(
        "SELECT * FROM products WHERE id=?",
        (id,)
    )

    product = cur.fetchone()

    quantity = product[4]

    if sold_qty <= quantity:

        new_qty = quantity - sold_qty

        cur.execute(
            '''
            UPDATE products
            SET quantity=?
            WHERE id=?
            ''',
            (new_qty, id)
        )

        selling_price = product[5]

        cost_price = product[6]

        total_profit = (
            float(selling_price)
            -
            float(cost_price)
        ) * sold_qty

        cur.execute(
            '''
            INSERT INTO sold_products(

                product_name,
                pack_size,
                unit,
                sold_qty,
                selling_price,
                cost_price,
                total_profit,
                season,
                festival,
                sold_date

            )

            VALUES(?,?,?,?,?,?,?,?,?,date('now'))
            ''',
            (
                product[1],
                product[2],
                product[3],
                sold_qty,
                selling_price,
                cost_price,
                total_profit,
                season,
                festival
            )
        )

        conn.commit()

    conn.close()

    return redirect('/sell')

# ---------------- SOLD PRODUCTS ----------------

@app.route('/sold_products')
def sold_products():

    conn = sqlite3.connect("supermarket.db")
    cur = conn.cursor()

    cur.execute("SELECT * FROM sold_products")

    data = cur.fetchall()

    conn.close()

    return render_template(
        'sold_products.html',
        data=data
    )
#-----------------Inventory---------------------
@app.route('/inventory')
def inventory():

    conn = sqlite3.connect("supermarket.db")
    cur = conn.cursor()

    today = str(date.today())

    cur.execute(
        '''
        SELECT * FROM products
        WHERE expiry >= ?
        ''',
        (today,)
    )

    data = cur.fetchall()

    conn.close()

    return render_template(
        'inventory.html',
        data=data,
        today=today
    )

# ---------------- ALERTS ----------------

@app.route('/alerts')
def alerts():

    conn = sqlite3.connect("supermarket.db")
    cur = conn.cursor()

    cur.execute(
        "SELECT * FROM products WHERE quantity <= 5"
    )
    low_stock = cur.fetchall()

    cur.execute(
        "SELECT * FROM products WHERE quantity = 0"
    )
    sold_out = cur.fetchall()

    today = str(date.today())

    cur.execute(
        "SELECT * FROM products WHERE expiry < ?",
        (today,)
    )

    expired = cur.fetchall()

    conn.close()

    return render_template(
        'alerts.html',
        low_stock=low_stock,
        sold_out=sold_out,
        expired=expired
    )

# ---------------- ANALYTICS ----------------

@app.route('/analytics')
def analytics():

    conn = sqlite3.connect("supermarket.db")
    cur = conn.cursor()

    cur.execute(
        '''
        SELECT name

        FROM products

        GROUP BY name

        HAVING COUNT(DISTINCT pack_size) >= 2
        '''
    )

    products = cur.fetchall()

    conn.close()

    return render_template(
        'analytics.html',
        products=products
    )
# ---------------- TOP SELLING CHART ----------------

@app.route('/top_chart')
def top_chart():

    conn = sqlite3.connect("supermarket.db")
    cur = conn.cursor()

    cur.execute(
        '''
        SELECT product_name,
        SUM(sold_qty)

        FROM sold_products

        GROUP BY product_name
        '''
    )

    data = cur.fetchall()

    products = []
    qty = []

    for row in data:

        products.append(row[0])
        qty.append(row[1])

    plt.figure(figsize=(10,5))

    plt.bar(products, qty, color='#2563eb')

    plt.title("Top Selling Products")

    plt.xlabel("Products")
    plt.ylabel("Sold Quantity")

    plt.xticks(rotation=15)

    plt.tight_layout()

    plt.savefig('static/charts/top_products.png')

    plt.close()

    conn.close()

    return render_template(
        'chart.html',
        title='Top Selling Products',
        image='charts/top_products.png'
    )

# ---------------- FESTIVAL CHART ----------------

@app.route('/festival_chart')
def festival_chart():

    conn = sqlite3.connect("supermarket.db")
    cur = conn.cursor()

    cur.execute(
        '''
        SELECT product_name, festival, sold_qty
        FROM sold_products
        WHERE festival != ''
        '''
    )

    data = cur.fetchall()

    labels = []
    qty = []

    for row in data:

        labels.append(row[0] + " - " + row[1])

        qty.append(row[2])

    plt.figure(figsize=(14,6))

    plt.bar(labels, qty)

    plt.xticks(rotation=20)

    plt.xlabel("Products & Festivals")

    plt.ylabel("Sold Quantity")

    plt.title("Festival Wise Product Sales")

    plt.tight_layout()

    plt.savefig('static/charts/festival.png')

    plt.close()

    conn.close()

    return render_template(
        'chart.html',
        title='Festival Sales',
        image='charts/festival.png'
    )

# ---------------- SEASON CHART ----------------

@app.route('/season_chart')
def season_chart():

    conn = sqlite3.connect("supermarket.db")
    cur = conn.cursor()

    cur.execute(
        '''
        SELECT product_name, season, sold_qty
        FROM sold_products
        WHERE season != ''
        '''
    )

    data = cur.fetchall()

    labels = []
    qty = []

    for row in data:

        labels.append(row[0] + " - " + row[1])

        qty.append(row[2])

    plt.figure(figsize=(14,6))

    plt.plot(labels, qty, marker='o', linewidth=3)

    plt.xticks(rotation=20)

    plt.xlabel("Products & Seasons")

    plt.ylabel("Sold Quantity")

    plt.title("Season Wise Product Sales")

    plt.grid(True)

    plt.tight_layout()

    plt.savefig('static/charts/season.png')

    plt.close()

    conn.close()

    return render_template(
        'chart.html',
        title='Season Sales',
        image='charts/season.png'
    )

# ---------------- DEMAND SUPPLY CHART ----------------

@app.route('/demand_supply_chart')
def demand_supply_chart():

    conn = sqlite3.connect("supermarket.db")
    cur = conn.cursor()

    today = str(date.today())

    cur.execute(
        '''
        SELECT name, demand, supply
        FROM products
        WHERE expiry >= ?
        ''',
        (today,)
    )

    data = cur.fetchall()

    products = []
    demand = []
    supply = []

    for row in data:

        products.append(row[0])

        demand.append(row[1])

        supply.append(row[2])

    x = range(len(products))

    plt.figure(figsize=(14,6))

    plt.bar(
        [i - 0.2 for i in x],
        demand,
        width=0.4,
        label='Demand'
    )

    plt.bar(
        [i + 0.2 for i in x],
        supply,
        width=0.4,
        label='Supply'
    )

    plt.xticks(
        x,
        products,
        rotation=15
    )

    plt.xlabel("Products")
    plt.ylabel("Values")

    plt.title("Demand vs Supply")

    plt.legend()

    plt.tight_layout()

    plt.savefig('static/charts/demand_supply.png')

    plt.close()

    conn.close()

    return render_template(
        'chart.html',
        title='Demand vs Supply',
        image='charts/demand_supply.png'
    )
# ---------------- PACK SIZE CHART --------------

@app.route('/pack_chart/<product_name>')
def pack_chart(product_name):

    conn = sqlite3.connect("supermarket.db")
    cur = conn.cursor()

    cur.execute(
        '''
        SELECT pack_size, SUM(sold_qty)

        FROM sold_products

        WHERE product_name = ?

        GROUP BY pack_size
        ''',
        (product_name,)
    )

    data = cur.fetchall()

    packs = []
    qty = []

    for row in data:

        packs.append(str(row[0]) + " Pack")
        qty.append(row[1])

    plt.figure(figsize=(8,5))

    plt.bar(packs, qty, color='#2563eb')

    plt.title(product_name + " Pack Comparison")

    plt.xlabel("Pack Size")
    plt.ylabel("Total Sold")

    plt.tight_layout()

    filename = product_name.replace(" ", "_") + "_pack.png"

    plt.savefig('static/charts/' + filename)

    plt.close()

    conn.close()

    return render_template(
        'chart.html',
        title=product_name + ' Pack Comparison',
        image='charts/' + filename
    )
#-------------delete---------------------
@app.route('/delete_product/<int:id>')
def delete_product(id):

    conn = sqlite3.connect("supermarket.db")
    cur = conn.cursor()

    cur.execute(
        "DELETE FROM products WHERE id=?",
        (id,)
    )

    conn.commit()
    conn.close()

    return redirect('/products')
#------------Monthly sales------------
@app.route('/monthly_sales_chart')
def monthly_sales_chart():

    conn = sqlite3.connect("supermarket.db")
    cur = conn.cursor()

    cur.execute("""
        SELECT strftime('%Y-%m', sold_date),
               SUM(sold_qty)
        FROM sold_products
        GROUP BY strftime('%Y-%m', sold_date)
        ORDER BY sold_date
    """)

    data = cur.fetchall()

    months = []
    sales = []

    for row in data:
        months.append(row[0])
        sales.append(row[1])

    plt.figure(figsize=(10,5))
    plt.bar(months, sales)

    plt.title("Monthly Sales")
    plt.xlabel("Month")
    plt.ylabel("Sold Quantity")

    plt.tight_layout()

    plt.savefig("static/charts/monthly_sales.png")
    plt.close()

    conn.close()

    return render_template(
        "chart.html",
        title="Monthly Sales",
        image="charts/monthly_sales.png"
    )
#------------Monthly profit----------
@app.route('/monthly_profit_chart')
def monthly_profit_chart():

    conn = sqlite3.connect("supermarket.db")
    cur = conn.cursor()

    cur.execute("""
        SELECT strftime('%Y-%m', sold_date),
               SUM(total_profit)
        FROM sold_products
        GROUP BY strftime('%Y-%m', sold_date)
        ORDER BY sold_date
    """)

    data = cur.fetchall()

    months = []
    profit = []

    for row in data:
        months.append(row[0])
        profit.append(row[1])

    plt.figure(figsize=(10,5))
    plt.plot(months, profit, marker='o')

    plt.title("Monthly Profit")
    plt.xlabel("Month")
    plt.ylabel("Profit")

    plt.grid(True)

    plt.tight_layout()

    plt.savefig("static/charts/monthly_profit.png")
    plt.close()

    conn.close()

    return render_template(
        "chart.html",
        title="Monthly Profit",
        image="charts/monthly_profit.png"
    )
#-----------Yearly sales--------------
@app.route('/yearly_sales_chart')
def yearly_sales_chart():

    conn = sqlite3.connect("supermarket.db")
    cur = conn.cursor()

    cur.execute("""
        SELECT strftime('%Y', sold_date),
               SUM(sold_qty)
        FROM sold_products
        GROUP BY strftime('%Y', sold_date)
    """)

    data = cur.fetchall()

    years = []
    sales = []

    for row in data:
        years.append(row[0])
        sales.append(row[1])

    plt.figure(figsize=(8,5))
    plt.bar(years, sales)

    plt.title("Yearly Sales")
    plt.xlabel("Year")
    plt.ylabel("Sold Quantity")

    plt.tight_layout()

    plt.savefig("static/charts/yearly_sales.png")
    plt.close()

    conn.close()

    return render_template(
        "chart.html",
        title="Yearly Sales",
        image="charts/yearly_sales.png"
    )
#-----------Yearly profit------------
@app.route('/yearly_profit_chart')
def yearly_profit_chart():

    conn = sqlite3.connect("supermarket.db")
    cur = conn.cursor()

    cur.execute("""
        SELECT strftime('%Y', sold_date),
               SUM(total_profit)
        FROM sold_products
        GROUP BY strftime('%Y', sold_date)
    """)

    data = cur.fetchall()

    years = []
    profit = []

    for row in data:
        years.append(row[0])
        profit.append(row[1])

    plt.figure(figsize=(8,5))
    plt.bar(years, profit)

    plt.title("Yearly Profit")
    plt.xlabel("Year")
    plt.ylabel("Profit")

    plt.tight_layout()

    plt.savefig("static/charts/yearly_profit.png")
    plt.close()

    conn.close()

    return render_template(
        "chart.html",
        title="Yearly Profit",
        image="charts/yearly_profit.png"
    )
# ---------------- MAIN ----------------

if __name__ == '__main__':

    if not os.path.exists('static/charts'):
        os.makedirs('static/charts')

    app.run(debug=True)