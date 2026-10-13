from flask import Flask, jsonify, request
from werkzeug.security import generate_password_hash, check_password_hash
from flask_cors import CORS
from models import db, User
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity

app = Flask(__name__)

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///tma.db'

app.config['SECRET_KEY'] = '1234'

app.config['JWT_SECRET_KEY'] = 'super-secret-key'
#app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

CORS(app)

JWTManager(app)
db.init_app(app)

def verify_password(user, password):
    if user.password.startswith(('scrypt:', 'pbkdf2:')):
        return check_password_hash(user.password, password)

    if user.password == password:
        user.password = generate_password_hash(password)
        db.session.commit()
        return True

    return False

@app.route("/register" , methods = ["GET" , "POST"])
def register():
    data = request.get_json()
    if not data:
        return jsonify({"error": "Invalid input"}), 400
    if request.method == "POST":
        username = data.get("username")
        password = data.get("password")
        email = data.get("email")
        role = data.get("role")

        user = User()
        user.username = username
        user.password = generate_password_hash(password)
        user.email = email
        user.role = role

        db.session.add(user)
        db.session.commit()

        return jsonify({"message": "Registration Successful"}), 201

    return jsonify({"error": "Method not allowed"}), 405

@app.route('/admin-login', methods = ['GET' , 'POST'])
def login():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Invalid input'}), 400

    if request.method == 'POST':
        username = data.get('username')
        password = data.get('password')
        role = data.get('role')

        user = User.query.filter_by(username=username, role=role).first()
        if user and verify_password(user, password):
            if user.role == 'admin':
                access_token = create_access_token(identity=str(user.id), additional_claims={'role': 'admin'})
                return jsonify({'message': 'Admin login successful', 'role': 'admin', 'access_token': access_token}), 200

            access_token = create_access_token(identity=str(user.id), additional_claims={'role': user.role})
            return jsonify({'message': 'Login successful', 'role': user.role, 'access_token': access_token}), 200

        return jsonify({'error': 'Invalid username, password, or role'}), 401

    return jsonify({'error': 'Method not allowed'}), 405

@app.route('/', methods = ['GET'])
@jwt_required()
def home():
    data = {
        'numbers': [1,2,3,4],
        'message': 'Hello, World'
        }
    return jsonify(data, 200)


if __name__ == '__main__':
    
    with app.app_context():
        db.create_all()
        if not User.query.filter_by(username = 'admin').first():
            admin = User()
            admin.username = 'admin'
            admin.email = 'admin@gmail.com'
            admin.password = generate_password_hash('admin123')
            admin.role = 'admin'
            db.session.add(admin)
            db.session.commit()
    app.run(debug = True)