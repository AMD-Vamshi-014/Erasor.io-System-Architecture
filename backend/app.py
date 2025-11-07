import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from passlib.hash import pbkdf2_sha256 as sha256
import jwt
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
migrate = Migrate(app, db)

class Role(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)
    role_id = db.Column(db.Integer, db.ForeignKey('role.id'))
    role = db.relationship('Role', backref=db.backref('users', lazy=True))
    profile = db.relationship('Profile', backref='user', uselist=False)

    def save_to_db(self):
        db.session.add(self)
        db.session.commit()

    @staticmethod
    def generate_hash(password):
        return sha256.hash(password)

    @staticmethod
    def verify_hash(password, hash):
        return sha256.verify(password, hash)

    def generate_token(self):
        payload = {
            'exp': datetime.utcnow() + timedelta(days=1),
            'iat': datetime.utcnow(),
            'sub': self.id
        }
        return jwt.encode(
            payload,
            app.config['SECRET_KEY'],
            algorithm='HS256'
        )

class Profile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120))
    email = db.Column(db.String(120), unique=True)
    phone_number = db.Column(db.String(20))
    resume_path = db.Column(db.String(200))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))

from functools import wraps
from flask import request, jsonify

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        if 'x-access-token' in request.headers:
            token = request.headers['x-access-token']

        if not token:
            return jsonify({'message': 'Token is missing!'}), 401

        try:
            data = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
            current_user = User.query.get(data['sub'])
        except:
            return jsonify({'message': 'Token is invalid!'}), 401

        return f(current_user, *args, **kwargs)

    return decorated

@app.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    username = data['username']
    password = data['password']
    role_name = data.get('role', 'student')

    if User.query.filter_by(username=username).first():
        return jsonify({'message': 'User already exists'}), 400

    role = Role.query.filter_by(name=role_name).first()
    if not role:
        role = Role(name=role_name)
        db.session.add(role)
        db.session.commit()

    user = User(
        username=username,
        password=User.generate_hash(password),
        role=role
    )
    user.save_to_db()

    return jsonify({'message': 'User created successfully'}), 201

@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data['username']
    password = data['password']

    user = User.query.filter_by(username=username).first()

    if not user or not User.verify_hash(password, user.password):
        return jsonify({'message': 'Invalid credentials'}), 401

    token = user.generate_token()
    return jsonify({'token': token})

@app.route('/profile', methods=['POST'])
@token_required
def create_profile(current_user):
    data = request.get_json()
    profile = Profile(
        full_name=data['full_name'],
        email=data['email'],
        phone_number=data['phone_number'],
        user_id=current_user.id
    )
    db.session.add(profile)
    db.session.commit()
    return jsonify({'message': 'Profile created successfully'})

@app.route('/profile', methods=['GET'])
@token_required
def get_profile(current_user):
    profile = Profile.query.filter_by(user_id=current_user.id).first()
    if not profile:
        return jsonify({'message': 'No profile found'}), 404
    return jsonify({
        'full_name': profile.full_name,
        'email': profile.email,
        'phone_number': profile.phone_number,
        'resume_path': profile.resume_path
    })

@app.route('/upload_resume', methods=['POST'])
@token_required
def upload_resume(current_user):
    if 'resume' not in request.files:
        return jsonify({'message': 'No file part'}), 400
    file = request.files['resume']
    if file.filename == '':
        return jsonify({'message': 'No selected file'}), 400
    if file:
        filename = f"{current_user.id}_{file.filename}"
        filepath = os.path.join('backend/resumes', filename)
        file.save(filepath)
        profile = Profile.query.filter_by(user_id=current_user.id).first()
        if not profile:
            profile = Profile(user_id=current_user.id)
        profile.resume_path = filepath
        db.session.add(profile)
        db.session.commit()
        return jsonify({'message': 'Resume uploaded successfully'})

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        # Create initial roles
        if not Role.query.filter_by(name='student').first():
            db.session.add(Role(name='student'))
        if not Role.query.filter_by(name='hod').first():
            db.session.add(Role(name='hod'))
        if not Role.query.filter_by(name='tpo').first():
            db.session.add(Role(name='tpo'))
        db.session.commit()
    app.run(debug=True)
