from flask import Flask

from .config import Config
from .extensions import db, login_manager


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    login_manager.init_app(app)

    from .models import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    # Register blueprints
    from .blueprints.auth import auth_bp
    from .blueprints.dashboard import dashboard_bp
    from .blueprints.customers import customers_bp
    from .blueprints.suppliers import suppliers_bp
    from .blueprints.items import items_bp
    from .blueprints.sales import sales_bp
    from .blueprints.sales_returns import sales_returns_bp
    from .blueprints.purchases import purchases_bp
    from .blueprints.payments import payments_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(customers_bp)
    app.register_blueprint(suppliers_bp)
    app.register_blueprint(items_bp)
    app.register_blueprint(sales_bp)
    app.register_blueprint(sales_returns_bp)
    app.register_blueprint(purchases_bp)
    app.register_blueprint(payments_bp)

    @app.context_processor
    def inject_globals():
        return {"company_name": app.config.get("COMPANY_NAME", "SwiftBook")}

    return app
