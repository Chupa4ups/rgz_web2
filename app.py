from flask import Flask, redirect
from rgz import rgz
import os

app = Flask(__name__)
app.register_blueprint(rgz)

app.secret_key = os.environ.get('SECRET_KEY') or os.urandom(24)
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'


@app.route('/')
def index():
    return redirect('/rgz/')