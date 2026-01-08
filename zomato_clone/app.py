from flask import Flask, render_template, session, redirect, url_for, request
import sqlite3

app = Flask(__name__)
app.secret_key = "zomato_secret"

# ---------------- IN-MEMORY ORDERS ----------------
ORDERS = []
ORDER_ID = 1


# ---------------- DATABASE ----------------
def get_db():
    conn = sqlite3.connect("zomato.db", timeout=10, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


# ---------------- HOME / RESTAURANTS ----------------
@app.route("/")
def restaurants():
    if "user" not in session:
        return redirect(url_for("login"))

    if session.get("city") != "Salem":
        return redirect(url_for("location"))

    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM restaurants WHERE city='Salem'")
    data = cur.fetchall()
    conn.close()

    return render_template("restaurants.html", restaurants=data)


# ---------------- MENU ----------------
@app.route("/menu/<int:restaurant_id>")
def menu(restaurant_id):
    session["restaurant_id"] = restaurant_id

    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        "SELECT id, item, price, image FROM menu WHERE restaurant_id=?",
        (restaurant_id,)
    )
    items = cur.fetchall()
    conn.close()

    return render_template("menu.html", menu=items)


# ---------------- ADD TO CART ----------------
@app.route("/add/<int:item_id>")
def add_to_cart(item_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT item, price FROM menu WHERE id=?", (item_id,))
    row = cur.fetchone()
    conn.close()

    if not row:
        return "Item not found"

    cart = session.get("cart", {})

    if str(item_id) in cart:
        cart[str(item_id)]["qty"] += 1
    else:
        cart[str(item_id)] = {
            "name": row["item"],
            "price": row["price"],
            "qty": 1
        }

    session["cart"] = cart
    session.modified = True
    return redirect(url_for("view_cart"))


# ---------------- CART ----------------
@app.route("/cart")
def view_cart():
    return render_template("cart.html", cart=session.get("cart", {}))


@app.route("/cart/increase/<int:item_id>")
def increase_qty(item_id):
    cart = session.get("cart", {})
    if str(item_id) in cart:
        cart[str(item_id)]["qty"] += 1
    session["cart"] = cart
    return redirect(url_for("view_cart"))


@app.route("/cart/decrease/<int:item_id>")
def decrease_qty(item_id):
    cart = session.get("cart", {})
    if str(item_id) in cart:
        cart[str(item_id)]["qty"] -= 1
        if cart[str(item_id)]["qty"] <= 0:
            del cart[str(item_id)]
    session["cart"] = cart
    return redirect(url_for("view_cart"))


# ---------------- CHECKOUT ----------------
@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    if "user" not in session:
        return redirect(url_for("login"))

    if not session.get("cart"):
        return redirect(url_for("restaurants"))

    if request.method == "POST":
        payment = request.form["payment"]
        if payment != "cod":
            return "Online payment coming soon"

        session["address"] = {
            "door": request.form["door"],
            "street": request.form["street"],
            "mobile": request.form["mobile"]
        }

        return redirect(url_for("place_order"))

    return render_template("checkout.html")


# ---------------- PLACE ORDER ----------------
@app.route("/place_order", methods=["POST"])
def place_order():

    global ORDER_ID

    cart = session.get("cart", {})
    if not cart:
        return redirect(url_for("restaurants"))

    order_items = []
    total = 0

    for item in cart.values():
        total += item["qty"] * item["price"]
        order_items.append(item)

    order = {
    "id": ORDER_ID,
    "user": session.get("user", "Guest"),
    "items": order_items,
    "total": total,
    "status": "pending",
    "address": {
        "door": request.form.get("door"),
        "street": request.form.get("street"),
        "mobile": request.form.get("mobile"),
        "payment": request.form.get("payment")
    }
}


    ORDERS.append(order)
    session["last_order_id"] = ORDER_ID
    ORDER_ID += 1

    session.pop("cart", None)

    return redirect(url_for("order_status"))


# ---------------- ORDER STATUS ----------------
@app.route("/order_status")
def order_status():
    order_id = session.get("last_order_id")
    if not order_id:
        return redirect(url_for("restaurants"))

    for order in ORDERS:
        if order["id"] == order_id:
            return render_template("order.html", order=order)

    return "Order not found"


# ---------------- AUTH ----------------
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form["name"]
        mobile = request.form["mobile"]
        password = request.form["password"]

        conn = get_db()
        cur = conn.cursor()
        try:
            cur.execute(
                "INSERT INTO users (name, mobile, password) VALUES (?,?,?)",
                (name, mobile, password)
            )
            conn.commit()
        except:
            conn.close()
            return "Mobile number already registered"

        conn.close()
        return redirect(url_for("login"))

    return render_template("signup.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        mobile = request.form["mobile"].strip()
        password = request.form["password"]

        conn = get_db()
        cur = conn.cursor()
        cur.execute(
            "SELECT name FROM users WHERE mobile=? AND password=?",
            (mobile, password)
        )
        user = cur.fetchone()
        conn.close()

        if user:
            # ✅ SAFE session reset
            session.pop("cart", None)

            session["user"] = user["name"]
            session["cart"] = {}

            return redirect(url_for("location"))

        return "Invalid mobile number or password"

    return render_template("login.html")




@app.route("/location", methods=["GET", "POST"])
def location():
    if request.method == "POST":
        session["city"] = request.form["city"]
        return redirect(url_for("restaurants"))
    return render_template("location.html")


# ---------------- ADMIN ----------------
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        if request.form["username"] == "admin" and request.form["password"] == "admin123":
            session["admin"] = True
            return redirect(url_for("admin_orders"))
        return "Invalid admin credentials"

    return render_template("admin_login.html")



@app.route("/admin/orders")
def admin_orders():
    if "admin" not in session:
        return redirect(url_for("admin_login"))
    return render_template("admin_orders.html", orders=ORDERS)



@app.route("/admin/accept/<int:order_id>", methods=["POST"])
def accept_order(order_id):
    if not session.get("admin"):
        return redirect(url_for("admin_login"))

    for order in ORDERS:
        if order["id"] == order_id:
            order["status"] = "accepted"
            order["delivery"] = {
                "name": request.form["delivery_name"],
                "mobile": request.form["delivery_mobile"]
            }

    return redirect(url_for("admin_orders"))




@app.route("/admin/logout")
def admin_logout():
    session.pop("admin", None)
    return redirect(url_for("admin_login"))


# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.pop("user", None)
    session.pop("cart", None)
    session.pop("city", None)
    return redirect(url_for("login"))



if __name__ == "__main__":
    app.run(debug=True)





