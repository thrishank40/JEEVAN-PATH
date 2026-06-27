import json
import hashlib
import os

AUTH_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'users.json')

def _ensure_file_exists():
    os.makedirs(os.path.dirname(AUTH_FILE), exist_ok=True)
    if not os.path.exists(AUTH_FILE):
        with open(AUTH_FILE, 'w') as f:
            json.dump({}, f)

def _hash_password(password):
    """Hash a password for storing."""
    return hashlib.sha256(password.encode('utf-8')).hexdigest()

def register_user(username, password):
    _ensure_file_exists()
    try:
        with open(AUTH_FILE, 'r') as f:
            users = json.load(f)
    except json.JSONDecodeError:
        users = {}
        
    if username in users:
        return False, "Username already exists."
        
    users[username] = {
        'password': _hash_password(password)
    }
    
    with open(AUTH_FILE, 'w') as f:
        json.dump(users, f)
        
    return True, "Registration successful."

def verify_user(username, password):
    _ensure_file_exists()
    try:
        with open(AUTH_FILE, 'r') as f:
            users = json.load(f)
    except json.JSONDecodeError:
        return False
        
    if username not in users:
        return False
        
    hashed_pwd = _hash_password(password)
    return users[username]['password'] == hashed_pwd
