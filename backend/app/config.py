import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me")
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", "sqlite:///" + os.path.join(BASE_DIR, "finreg.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    AUTH_ALLOW_ROLE_HEADER = os.getenv("AUTH_ALLOW_ROLE_HEADER", "1") == "1"
