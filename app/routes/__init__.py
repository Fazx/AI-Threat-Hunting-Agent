def register_blueprints(app):
    from app.routes.projects import projects_bp
    from app.routes.hunting import hunting_bp
    from app.routes.settings import settings_bp

    app.register_blueprint(projects_bp)
    app.register_blueprint(hunting_bp)
    app.register_blueprint(settings_bp)
