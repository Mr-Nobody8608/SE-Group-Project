from werkzeug.security import check_password_hash, generate_password_hash


def create_user_record(username: str, name: str, email: str, phone: str, plain_password: str, role: str = "PASSENGER") -> dict:
    clean_username = username.strip()
    clean_email = email.strip().lower()
    if len(clean_username) < 3:
        raise ValueError("Username must be at least 3 characters long.")
    if len(plain_password) < 8:
        raise ValueError("Password must be at least 8 characters long.")

    password_hash = generate_password_hash(plain_password, method="pbkdf2:sha256:600000")
    return {
        "username": clean_username,
        "name": name.strip(),
        "email": clean_email,
        "phone": phone.strip(),
        "password_hash": password_hash,
        "role": role,
    }


def verify_user_credentials(stored_hash: str, candidate_password: str) -> bool:
    if not stored_hash or not candidate_password:
        return False
    return check_password_hash(stored_hash, candidate_password)
