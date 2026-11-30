import os

from dotenv import load_dotenv

load_dotenv()

from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402

app = create_app()

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        from app.services.auth import ensure_default_users

        ensure_default_users()
    app.run(host="127.0.0.1", port=5000, debug=True)
