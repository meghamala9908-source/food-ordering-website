import os
import sqlite3
from flask import Flask, request, session, redirect, url_for, render_template_string

app = Flask(__name__)
app.secret_key = os.urandom(24)
DB = "food.db"

MENU = [("Chicken Biryani", 220), ("Veg Biryani", 160), ("Masala Dosa", 70),
        ("Idli (4)", 50), ("Paneer Butter Masala", 180), ("Gulab Jamun (2)", 40)]


def query(sql, args=()):
    con = sqlite3.connect(DB)
    with con:
        cur = con.execute(sql, args)
        rows, last = cur.fetchall(), cur.lastrowid
    con.close()
    return rows, last


def setup():
    query("CREATE TABLE IF NOT EXISTS menu (id INTEGER PRIMARY KEY, name TEXT UNIQUE, price INTEGER)")
    query("""CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY, name TEXT, phone TEXT,
             address TEXT, total INTEGER, created TEXT DEFAULT CURRENT_TIMESTAMP)""")
    query("CREATE TABLE IF NOT EXISTS order_items (order_id INTEGER, item TEXT, price INTEGER, qty INTEGER)")
    for item in MENU:
        query("INSERT OR IGNORE INTO menu (name, price) VALUES (?, ?)", item)


PAGE = """<!doctype html><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ruchi Kitchen</title>
<style>
body{font-family:system-ui,sans-serif;max-width:600px;margin:auto;padding:16px;background:#fffdf5;color:#232018}
h1{background:#1f5c3a;color:#ffd84d;padding:18px;border-radius:8px}
.row{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:12px 0;border-bottom:1px dashed #b9b29a}
button{background:#1f5c3a;color:#fff;border:0;border-radius:6px;padding:9px 16px}
input,textarea{width:100%;box-sizing:border-box;padding:9px;margin:5px 0}
.msg{background:#ffd84d;padding:10px;border-radius:6px}
</style>
<h1>Ruchi Kitchen</h1>
{% if msg %}<p class="msg">{{ msg }}</p>{% endif %}
<h2>Menu</h2>
{% for id, name, price in menu %}
<form class="row" method="post" action="{{ url_for('add', item_id=id) }}">
<span>{{ name }}<br><b>₹{{ price }}</b></span><button>Add</button></form>
{% endfor %}
<h2>Your cart</h2>
{% for id, name, price, qty in cart %}
<form class="row" method="post" action="{{ url_for('remove', item_id=id) }}">
<span>{{ name }} × {{ qty }} = ₹{{ price * qty }}</span><button>Remove one</button></form>
{% else %}<p>Cart is empty. Add a dish from the menu.</p>{% endfor %}
{% if cart %}
<h3>Total: ₹{{ total }}</h3>
<form method="post" action="{{ url_for('order') }}">
<input name="name" placeholder="Name" required>
<input name="phone" placeholder="10-digit phone" pattern="[0-9]{10}" required>
<textarea name="address" placeholder="Delivery address" required></textarea>
<button>Place order (cash on delivery)</button></form>
{% endif %}"""


def cart_rows():
    cart = session.get("cart", {})
    return [(i, n, p, cart[str(i)]) for i, n, p in query("SELECT * FROM menu")[0] if str(i) in cart]


@app.route("/")
def home():
    cart = cart_rows()
    return render_template_string(PAGE, menu=query("SELECT * FROM menu")[0], cart=cart,
                                  total=sum(p * q for _, _, p, q in cart),
                                  msg=session.pop("msg", None))


def change(item_id, step):
    cart = session.get("cart", {})
    key = str(item_id)
    cart[key] = cart.get(key, 0) + step
    if cart[key] <= 0:
        cart.pop(key)
    session["cart"] = cart
    return redirect(url_for("home"))


@app.post("/add/<int:item_id>")
def add(item_id):
    return change(item_id, 1)


@app.post("/remove/<int:item_id>")
def remove(item_id):
    return change(item_id, -1)


@app.post("/order")
def order():
    cart = cart_rows()
    name, phone, address = (request.form.get(k, "").strip() for k in ("name", "phone", "address"))
    if not (cart and name and address and len(phone) == 10 and phone.isdigit()):
        session["msg"] = "Fill all details and add at least one dish."
        return redirect(url_for("home"))
    total = sum(p * q for _, _, p, q in cart)
    _, order_id = query("INSERT INTO orders (name, phone, address, total) VALUES (?, ?, ?, ?)",
                        (name, phone, address, total))
    for _, item, price, qty in cart:
        query("INSERT INTO order_items VALUES (?, ?, ?, ?)", (order_id, item, price, qty))
    session["cart"] = {}
    session["msg"] = f"Order #{order_id} placed. Total ₹{total}."
    return redirect(url_for("home"))


setup()

if __name__ == "__main__":
    app.run(debug=True)
