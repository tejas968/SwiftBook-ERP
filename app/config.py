import os

BASE_DIR = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "swiftbook-dev-secret-key")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "sqlite:///" + os.path.join(BASE_DIR, "swiftbook.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    COMPANY_NAME = os.environ.get("COMPANY_NAME", "SwiftBook")
