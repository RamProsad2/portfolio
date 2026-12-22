import os
import secrets
from flask import Flask, render_template, redirect, url_for, session, request
import requests

app = Flask(__name__)

# Use SECRET_KEY from env; fallback for local dev only
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-secret-change-me")

# --- Yandex OAuth configuration ---
YANDEX_CLIENT_ID = os.environ.get(
    "YANDEX_CLIENT_ID", "8b22aac031f04393892dfaecb19e1971"
)
YANDEX_CLIENT_SECRET = os.environ.get(
    "YANDEX_CLIENT_SECRET", "cab0f433c2334a29977f822f1d49b263"
)
YANDEX_REDIRECT_URI = os.environ.get(
    "YANDEX_REDIRECT_URI", "http://127.0.0.1:5000/callback"
)

YANDEX_AUTH_URL = "https://oauth.yandex.ru/authorize"
YANDEX_TOKEN_URL = "https://oauth.yandex.ru/token"
YANDEX_USERINFO_URL = "https://login.yandex.ru/info"


# Home route
@app.route('/')
def home():
    user = session.get('user')
    return render_template('index.html', user=user)


# Facebook login route
@app.route('/login/facebook')
def login_facebook():
    return redirect("https://www.facebook.com/ramprosad.dibosh")


# VK login route
@app.route('/login/vk')
def login_vk():
    return redirect("https://vk.com/id757408051")


# --- Yandex OAuth: Step 1 - Redirect to Yandex ---
@app.route('/login/yandex')
def yandex_login():
    state = secrets.token_urlsafe(16)
    session['oauth_state'] = state

    params = (
        f"?response_type=code"
        f"&client_id={YANDEX_CLIENT_ID}"
        f"&redirect_uri={YANDEX_REDIRECT_URI}"
        f"&state={state}"
        f"&scope=login:email%20login:info"
    )
    return redirect(YANDEX_AUTH_URL + params)


# --- Yandex OAuth: Step 2 - Handle callback ---
@app.route('/callback')
def yandex_callback():
    error = request.args.get('error')
    if error:
        return f"Yandex OAuth error: {error}", 400

    code = request.args.get('code')
    state = request.args.get('state')

    if not code or state != session.pop('oauth_state', None):
        return "Invalid OAuth state or missing code", 400

    token_resp = requests.post(
        YANDEX_TOKEN_URL,
        data={
            'grant_type': 'authorization_code',
            'code': code,
            'client_id': YANDEX_CLIENT_ID,
            'client_secret': YANDEX_CLIENT_SECRET,
            'redirect_uri': YANDEX_REDIRECT_URI,
        },
        timeout=10,
    )
    token_data = token_resp.json()
    access_token = token_data.get('access_token')

    if not access_token:
        return f"Failed to get access token: {token_data}", 400

    info_resp = requests.get(
        YANDEX_USERINFO_URL,
        params={'format': 'json'},
        headers={'Authorization': f'OAuth {access_token}'},
        timeout=10,
    )
    info = info_resp.json()

    session['user'] = {
        'id': info.get('id'),
        'name': info.get('real_name') or info.get('display_name') or info.get('login', 'User'),
        'email': info.get('default_email', ''),
        'login': info.get('login', ''),
    }

    return redirect(url_for('home'))


# --- Logout ---
@app.route('/logout')
def logout():
    session.pop('user', None)
    session.pop('oauth_state', None)
    return redirect(url_for('home'))


# Error handling route
@app.errorhandler(404)
def page_not_found(e):
    if os.path.exists(os.path.join(app.template_folder or 'templates', '404.html')):
        return render_template('404.html'), 404
    return "<h1>404 - Page Not Found</h1><a href='/'>Go Home</a>", 404


if __name__ == '__main__':
    app.run(debug=True)