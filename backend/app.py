from flask import Flask, jsonify
from models import db, User

app = Flask(__name__)

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///tma.db'
#app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

@app.route("/register" , methods = ["GET" , "POST"])
def register():
    return jsonify({'message': 'Registration endpoint'}), 200


@app.route('/', methods = ['GET'])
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
            admin.password = 'admin123'
            admin.role = 'admin'
            db.session.add(admin)
            db.session.commit()
    app.run(debug = True)