from flask import request, jsonify
from flask.views import MethodView
from passlib.hash import bcrypt

from pygmy.model import UserManager, LinkManager
from pygmy.validator.user import UserSchema
from pygmy.validator.link import LinkSchema, ValidationError
from pygmy.app.auth import APITokenAuth, TokenAuth
from pygmy.core.logger import log


class UserApi(MethodView):
    """Signup and get user info"""
    schema = UserSchema()

    @APITokenAuth.token_required()
    def get(self, user_id=None):
        user = None
        params = dict()
        if user_id is not None:
            user = UserManager().get(user_id)
        elif request.args.get('email'):
            params['email'] = request.args.get('email')
            user = UserManager().find(**params)
        if user is None:
            return jsonify(dict(error="User not found")), 404
        if user.email != APITokenAuth.get_jwt_identity():
            return jsonify(error='Access denied'), 403
        result = self.schema.dump(user)
        return jsonify(result), 200

    def post(self):
        # TODO: post should behave like upsert
        manager = UserManager()
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify(dict(error='Expected a JSON object.')), 400
        try:
            data = self.schema.load(payload)
        except ValidationError as errors:
            log.error('Error in the request payload %s', errors)
            err_msg = errors.messages_dict
            return jsonify(err_msg), 400

        if manager.find(email=data['email']):
            return jsonify(dict(error='User exists')), 400
        user = manager.add(**data)
        result = self.schema.dump(user)
        tokens = TokenAuth().create_token(
            identity=payload.get('email'))
        result.update(tokens)
        return jsonify(result), 201


class Auth(MethodView):
    """User login class."""
    schema = UserSchema()

    def post(self):
        params = request.get_json(silent=True)
        if not isinstance(params, dict):
            return jsonify(dict(error='Expected a JSON object.')), 400
        email = params.get('email')
        password = params.get('password')
        if not email or not isinstance(email, str):
            return jsonify(dict(error="Missing email required.")), 400
        if not password or not isinstance(password, str):
            return jsonify(dict(error="Missing password required.")), 400

        user = UserManager().find(email=email)
        if user is None or user.is_deleted or email != user.email:
            return jsonify(dict(error="Invalid username or password.")), 401
        try:
            valid_password = bcrypt.verify(password, user.password)
        except ValueError:
            valid_password = False
        if not valid_password:
            return jsonify(dict(error="Invalid username or password.")), 401
        result = self.schema.dump(user)
        tokens = TokenAuth().create_token(identity=email)
        result.update(tokens)
        return jsonify(result), 200


@APITokenAuth.token_required()
def get_links(user_id=None):
    """Get all links that belong to user `user_id`"""
    # TODO: get auth required from settings and get user links by id

    manager = LinkManager()
    schema = LinkSchema()
    if request.method == 'GET':
        user_email = APITokenAuth.get_jwt_identity()
        if not user_email:
            return jsonify(dict(error='Invalid/expired token passed')), 400
        user = UserManager().get_by_email(email=user_email)
        if not user:
            return jsonify(dict(error='Invalid/expired token passed')), 400
        links = manager.get_by_owner(owner_id=user.id)
        if not links:
            return jsonify([]), 200
        result = schema.dump(links, many=True)
        return jsonify(result)
