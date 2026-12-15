from flask import Flask, render_template, request, jsonify, redirect
import sqlite3
import re

app = Flask(__name__)

DATABASE = "foodiehub.db"


def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def create_tables():
    conn = get_db_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            order_id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            total_amount REAL NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS order_items (
            item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            food_name TEXT NOT NULL,
            price REAL NOT NULL,
            quantity INTEGER NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders(order_id)
        )
    """)

    columns = conn.execute("PRAGMA table_info(orders)").fetchall()
    column_names = [column["name"] for column in columns]

    if "status" not in column_names:
        conn.execute("ALTER TABLE orders ADD COLUMN status TEXT DEFAULT 'Pending'")
    if "customer_name" not in column_names:
        conn.execute("ALTER TABLE orders ADD COLUMN customer_name TEXT DEFAULT 'Guest'")
    if "phone" not in column_names:
        conn.execute("ALTER TABLE orders ADD COLUMN phone TEXT DEFAULT ''")
    if "address" not in column_names:
        conn.execute("ALTER TABLE orders ADD COLUMN address TEXT DEFAULT ''")

    conn.commit()
    conn.close()


@app.route('/')
def home():
    return render_template('index.html')


@app.route('/orders')
def view_orders():
    conn = get_db_connection()

    orders = conn.execute(
        "SELECT * FROM orders ORDER BY order_id DESC"
    ).fetchall()

    order_items = conn.execute(
        "SELECT * FROM order_items"
    ).fetchall()

    conn.close()

    total_orders = len(orders)
    pending_orders = sum(1 for o in orders if o['status'] == 'Pending')
    total_revenue = sum(o['total_amount'] for o in orders)

    return render_template(
        'orders.html',
        orders=orders,
        order_items=order_items,
        total_orders=total_orders,
        pending_orders=pending_orders,
        total_revenue=total_revenue
    )


@app.route('/checkout', methods=['POST'])
def checkout():
    data = request.get_json()
    if not data:
        return jsonify({'message': 'Invalid request!'}), 400

    cart = data.get('cart', [])
    customer_name = data.get('customer_name', '').strip()
    phone = data.get('phone', '').strip()
    address = data.get('address', '').strip()

    if not cart:
        return jsonify({'message': 'Cart is empty!'}), 400
    if len(customer_name) < 2:
        return jsonify({'message': 'Please enter a valid name!'}), 400
    if not re.match(r'^[6-9]\d{9}$', phone):
        return jsonify({'message': 'Please enter a valid 10-digit phone number!'}), 400
    if len(address) < 5:
        return jsonify({'message': 'Please enter a valid delivery address!'}), 400

    try:
        total = 0
        for item in cart:
            if item.get('price', 0) <= 0 or item.get('quantity', 0) <= 0:
                return jsonify({'message': 'Invalid item price or quantity!'}), 400
            total += item['price'] * item['quantity']

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(
            "INSERT INTO orders (total_amount, customer_name, phone, address) VALUES (?, ?, ?, ?)",
            (total, customer_name, phone, address)
        )
        order_id = cursor.lastrowid

        for item in cart:
            cursor.execute("""
                INSERT INTO order_items (order_id, food_name, price, quantity)
                VALUES (?, ?, ?, ?)
            """, (order_id, item['name'], item['price'], item['quantity']))

        conn.commit()
        conn.close()

        return jsonify({
            'message': 'Order saved successfully!',
            'order_id': order_id,
            'total': total
        })
    except Exception as e:
        return jsonify({'message': 'Server error while saving order.'}), 500


@app.route('/update_status/<int:order_id>', methods=['POST'])
def update_status(order_id):
    new_status = request.form.get('status')

    if new_status not in ['Pending', 'Preparing', 'Delivered']:
        return redirect('/orders')

    conn = get_db_connection()

    conn.execute(
        "UPDATE orders SET status = ? WHERE order_id = ?",
        (new_status, order_id)
    )

    conn.commit()
    conn.close()

    return redirect(f'/orders#order-{order_id}')


@app.route('/delete_order/<int:order_id>', methods=['POST'])
def delete_order(order_id):
    conn = get_db_connection()
    conn.execute("DELETE FROM order_items WHERE order_id = ?", (order_id,))
    conn.execute("DELETE FROM orders WHERE order_id = ?", (order_id,))
    conn.commit()
    conn.close()
    return redirect('/orders')


@app.route('/order/<int:order_id>')
def order_detail(order_id):
    conn = get_db_connection()
    order = conn.execute("SELECT * FROM orders WHERE order_id = ?", (order_id,)).fetchone()
    items = conn.execute("SELECT * FROM order_items WHERE order_id = ?", (order_id,)).fetchall()
    conn.close()

    if not order:
        return render_template('404.html'), 404

    return render_template('order_detail.html', order=order, items=items)


@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404


if __name__ == '__main__':
    create_tables()
    app.run(debug=True)
