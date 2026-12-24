import datetime
import os
from flask import request, jsonify

from flask import Flask
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from pygmy.config import config

app = Flask(__name__)
_cors_origins = [
    o.strip() for o in os.environ.get('PYGMY_CORS_ORIGINS', '').split(',')
    if o.strip()
]
if _cors_origins:
    CORS(app, origins=_cors_origins)
app.config['DEBUG'] = config.debug
app.config['MAX_CONTENT_LENGTH'] = 256 * 1024

@app.before_request
def demo_accounts_disabled():
    if os.environ.get('PYGMY_DEMO_MODE') == '1':
        if (request.path.startswith('/api/user') or
                request.path.rstrip('/') in ('/api/login', '/token/refresh')):
            return jsonify(error='Signup and login are not available in the demo. Self-host Pygmy from GitHub to use accounts.'), 403


@app.after_request
def add_security_headers(response):
    response.headers.setdefault('X-Content-Type-Options', 'nosniff')
    response.headers.setdefault('X-Frame-Options', 'DENY')
    response.headers.setdefault('Referrer-Policy', 'no-referrer')
    if (request.path.startswith('/api/user') or
            request.path.rstrip('/') in ('/api/login', '/token/refresh')):
        response.headers.setdefault('Cache-Control', 'private, no-store')
    return response


app.config.setdefault('JWT_ACCESS_TOKEN_EXPIRES', datetime.timedelta(minutes=1))
app.config.setdefault('JWT_REFRESH_TOKEN_EXPIRES', datetime.timedelta(days=7))
app.config.setdefault('JWT_HEADER_NAME', 'JWT_Authorization')
app.secret_key = config.secret
# Set the JWT key explicitly instead of relying on the SECRET_KEY fallback.
app.config['JWT_SECRET_KEY'] = config.secret

jwt = JWTManager(app)

# This import is required. Removing this will break all hell loose.
import pygmy.rest.urls as _


def run():
    app.run(host=config.host, port=int(config.port))
