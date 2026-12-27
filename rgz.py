from flask import Blueprint, render_template, request, session, redirect
import psycopg2
from psycopg2.extras import RealDictCursor
from werkzeug.security import check_password_hash
import os

rgz = Blueprint('rgz', __name__)


def db_connect():
    conn = psycopg2.connect(
        host=os.getenv('DB_HOST', 'localhost'),
        database=os.getenv('DB_NAME', 'rgz_web'),
        user=os.getenv('DB_USER', 'warehouse_user'),
        password=os.getenv('DB_PASSWORD', 'qwerty12345')
    )
    cur = conn.cursor(cursor_factory=RealDictCursor)

    return conn, cur


def db_close(conn, cur):
    conn.commit()
    cur.close()
    conn.close()


def get_quantity():
    quantity = request.form.get('quantity', '').strip()

    if not quantity.isascii() or not quantity.isdigit() or len(quantity) > 9:
        return 0

    return int(quantity)


def get_available(cur, product_id):
    cur.execute("SELECT quantity FROM products WHERE id=%s;", (product_id,))
    quantity = cur.fetchone()['quantity']

    cur.execute("SELECT SUM(quantity) AS total FROM order_items WHERE product_id=%s AND paid=false;",
                (product_id,))
    reserved = cur.fetchone()['total'] or 0

    return quantity - reserved


@rgz.route('/rgz/login', methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        return render_template('rgz/login.html')

    login = request.form.get('login', '').strip()
    password = request.form.get('password', '')

    if not login or not password:
        return render_template('rgz/login.html', error='Заполните все поля')

    if len(login) > 50 or len(password) > 128 or not login.isascii() or not password.isascii():
        return render_template('rgz/login.html', error='Некорректный логин или пароль')

    conn, cur = db_connect()
    cur.execute("SELECT * FROM users WHERE login=%s;", (login,))
    user = cur.fetchone()
    db_close(conn, cur)

    if not user or not check_password_hash(user['password'], password):
        return render_template('rgz/login.html', error='Логин и/или пароль неверны')

    session['login'] = login
    session['user_id'] = user['id']
    return redirect('/rgz/')


@rgz.route('/rgz/')
def lab():
    if not session.get('login'):
        return redirect('/rgz/login')

    page = request.args.get('page', '1')

    if not page.isascii() or not page.isdigit() or len(page) > 6 or int(page) < 1:
        page = 1
    else:
        page = int(page)

    conn, cur = db_connect()
    cur.execute("SELECT COUNT(*) AS total FROM products WHERE active=true;")
    total = cur.fetchone()['total']
    pages = max(1, (total + 49) // 50)

    if page > pages:
        page = pages

    cur.execute("SELECT * FROM products WHERE active=true ORDER BY id LIMIT 50 OFFSET %s;",
                ((page-1)*50,))
    products = cur.fetchall()

    for product in products:
        product['available'] = get_available(cur, product['id'])

    db_close(conn, cur)
    return render_template('rgz/rgz.html', products=products, page=page, pages=pages,
                           error=session.pop('error', None))


@rgz.route('/rgz/add', methods=['GET', 'POST'])
def add():
    if not session.get('login'):
        return redirect('/rgz/login')

    if request.method == 'GET':
        return render_template('rgz/add.html')

    article = request.form.get('article', '').strip().upper()
    name = request.form.get('name', '').strip()
    quantity = get_quantity()

    if not article or len(article) > 30 or not name or len(name) > 100 or quantity <= 0:
        return render_template('rgz/add.html', error='Проверьте артикул, название и количество',
                               article=article, name=name)

    conn, cur = db_connect()
    cur.execute("SELECT * FROM products WHERE article=%s FOR UPDATE;", (article,))
    product = cur.fetchone()

    if product:
        if product['name'] != name:
            db_close(conn, cur)
            return render_template('rgz/add.html', error='Этот артикул уже принадлежит другому товару',
                                   article=article, name=name)

        if product['quantity'] + quantity > 999999999:
            db_close(conn, cur)
            return render_template('rgz/add.html', error='Слишком большое количество',
                                   article=article, name=name)

        cur.execute("UPDATE products SET quantity=quantity+%s, active=true WHERE id=%s;",
                    (quantity, product['id']))
    else:
        cur.execute("INSERT INTO products (article, name, quantity) VALUES (%s, %s, %s);",
                    (article, name, quantity))

    db_close(conn, cur)
    return redirect('/rgz/')


@rgz.route('/rgz/delete/<int:product_id>', methods=['POST'])
def delete(product_id):
    if not session.get('login'):
        return redirect('/rgz/login')

    conn, cur = db_connect()
    cur.execute("SELECT id FROM products WHERE id=%s FOR UPDATE;", (product_id,))
    product = cur.fetchone()

    if not product:
        db_close(conn, cur)
        return redirect('/rgz/')

    cur.execute("SELECT * FROM order_items WHERE product_id=%s AND paid=false;", (product_id,))

    if cur.fetchone():
        db_close(conn, cur)
        session['error'] = 'Нельзя удалить товар из неоплаченного заказа'
        return redirect('/rgz/')

    cur.execute("DELETE FROM cart WHERE product_id=%s;", (product_id,))

    cur.execute("SELECT * FROM order_items WHERE product_id=%s;", (product_id,))
    if cur.fetchone():
        cur.execute("UPDATE products SET active=false, quantity=0 WHERE id=%s;", (product_id,))
    else:
        cur.execute("DELETE FROM products WHERE id=%s;", (product_id,))

    db_close(conn, cur)
    return redirect('/rgz/')


@rgz.route('/rgz/cart/add/<int:product_id>', methods=['POST'])
def cart_add(product_id):
    if not session.get('login'):
        return redirect('/rgz/login')

    quantity = get_quantity()

    if quantity <= 0:
        session['error'] = 'Введите положительное целое количество'
        return redirect('/rgz/')

    conn, cur = db_connect()
    cur.execute("SELECT * FROM products WHERE id=%s AND active=true FOR UPDATE;", (product_id,))
    product = cur.fetchone()

    if not product:
        db_close(conn, cur)
        session['error'] = 'Товар не найден'
        return redirect('/rgz/')

    cur.execute("SELECT * FROM cart WHERE user_id=%s AND product_id=%s;",
                (session['user_id'], product_id))
    item = cur.fetchone()

    if item:
        quantity = quantity + item['quantity']

    if quantity > get_available(cur, product_id):
        db_close(conn, cur)
        session['error'] = 'Недостаточно товара на складе'
        return redirect('/rgz/')

    if item:
        cur.execute("UPDATE cart SET quantity=%s WHERE user_id=%s AND product_id=%s;",
                    (quantity, session['user_id'], product_id))
    else:
        cur.execute("INSERT INTO cart (user_id, product_id, quantity) VALUES (%s, %s, %s);",
                    (session['user_id'], product_id, quantity))

    db_close(conn, cur)
    return redirect('/rgz/')


@rgz.route('/rgz/cart')
def cart():
    if not session.get('login'):
        return redirect('/rgz/login')

    conn, cur = db_connect()
    cur.execute("SELECT cart.product_id, products.article, products.name, cart.quantity "
                "FROM cart JOIN products ON cart.product_id=products.id WHERE cart.user_id=%s ORDER BY products.id;",
                (session['user_id'],))
    items = cur.fetchall()
    db_close(conn, cur)

    return render_template('rgz/cart.html', items=items, error=session.pop('error', None))


@rgz.route('/rgz/cart/delete/<int:product_id>', methods=['POST'])
def cart_delete(product_id):
    if not session.get('login'):
        return redirect('/rgz/login')

    conn, cur = db_connect()
    cur.execute("DELETE FROM cart WHERE user_id=%s AND product_id=%s;",
                (session['user_id'], product_id))
    db_close(conn, cur)

    return redirect('/rgz/cart')


@rgz.route('/rgz/cart/finish', methods=['POST'])
def finish():
    if not session.get('login'):
        return redirect('/rgz/login')

    conn, cur = db_connect()

    cur.execute("SELECT products.id FROM products JOIN cart ON cart.product_id=products.id "
                "WHERE cart.user_id=%s ORDER BY products.id FOR UPDATE OF products;",
                (session['user_id'],))
    cur.fetchall()

    cur.execute("SELECT * FROM cart WHERE user_id=%s ORDER BY product_id FOR UPDATE;", (session['user_id'],))
    items = cur.fetchall()

    if not items:
        db_close(conn, cur)
        session['error'] = 'Накладная пуста'
        return redirect('/rgz/cart')

    for item in items:
        cur.execute("SELECT active FROM products WHERE id=%s;", (item['product_id'],))
        product = cur.fetchone()

        if not product or not product['active'] or item['quantity'] > get_available(cur, item['product_id']):
            db_close(conn, cur)
            session['error'] = 'Недостаточно товара. Проверьте накладную'
            return redirect('/rgz/cart')

    cur.execute("INSERT INTO orders (user_id) VALUES (%s) RETURNING id;",
                (session['user_id'],))
    order_id = cur.fetchone()['id']

    for item in items:
        cur.execute("INSERT INTO order_items (order_id, product_id, quantity) VALUES (%s, %s, %s);",
                    (order_id, item['product_id'], item['quantity']))

    cur.execute("DELETE FROM cart WHERE user_id=%s;", (session['user_id'],))
    db_close(conn, cur)

    return redirect('/rgz/orders')


@rgz.route('/rgz/orders')
def orders():
    if not session.get('login'):
        return redirect('/rgz/login')

    conn, cur = db_connect()
    cur.execute("SELECT * FROM orders ORDER BY id DESC;")
    orders = cur.fetchall()

    for order in orders:
        cur.execute("SELECT order_items.*, products.article, products.name FROM order_items "
                    "JOIN products ON order_items.product_id=products.id "
                    "WHERE order_id=%s ORDER BY product_id;", (order['id'],))
        order['items'] = cur.fetchall()
        order['status'] = 'Оплачен'

        for item in order['items']:
            if not item['paid']:
                order['status'] = 'Неоплачен'

    db_close(conn, cur)
    return render_template('rgz/orders.html', orders=orders, error=session.pop('error', None))


@rgz.route('/rgz/orders/pay/<int:order_id>/<int:product_id>', methods=['POST'])
def pay(order_id, product_id):
    if not session.get('login'):
        return redirect('/rgz/login')

    conn, cur = db_connect()
    cur.execute("SELECT * FROM products WHERE id=%s FOR UPDATE;", (product_id,))
    product = cur.fetchone()

    cur.execute("SELECT * FROM order_items WHERE order_id=%s AND product_id=%s FOR UPDATE;",
                (order_id, product_id))
    item = cur.fetchone()

    if not product or not item or item['paid']:
        db_close(conn, cur)
        session['error'] = 'Позиция не найдена или уже оплачена'
        return redirect('/rgz/orders')

    if item['quantity'] > product['quantity']:
        db_close(conn, cur)
        session['error'] = 'Недостаточно товара на складе'
        return redirect('/rgz/orders')

    cur.execute("UPDATE products SET quantity=quantity-%s WHERE id=%s;",
                (item['quantity'], product_id))
    cur.execute("UPDATE order_items SET paid=true WHERE order_id=%s AND product_id=%s;",
                (order_id, product_id))
    db_close(conn, cur)

    return redirect('/rgz/orders')


@rgz.route('/rgz/logout', methods=['POST'])
def logout():
    session.clear()
    return redirect('/rgz/login')


@rgz.route('/rgz/account', methods=['GET', 'POST'])
def account():
    if not session.get('login'):
        return redirect('/rgz/login')

    if request.method == 'GET':
        return render_template('rgz/account.html')

    password = request.form.get('password', '')

    if not password or len(password) > 128:
        return render_template('rgz/account.html', error='Введите пароль')

    conn, cur = db_connect()
    cur.execute("SELECT * FROM users WHERE id=%s;", (session['user_id'],))
    user = cur.fetchone()

    if not user or not check_password_hash(user['password'], password):
        db_close(conn, cur)
        return render_template('rgz/account.html', error='Неверный пароль')

    cur.execute("DELETE FROM users WHERE id=%s;", (session['user_id'],))
    db_close(conn, cur)

    session.clear()
    return redirect('/rgz/login')
