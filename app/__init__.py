"""AutoGestión · Software para la gestión de talleres automotrices."""
import logging
from flask import Flask, jsonify, redirect, request, send_from_directory
from .config import Config
from .contenedor import Contenedor
from .domain.excepciones import DominioError


def create_app(config_obj=Config, notificador=None):
    app = Flask(__name__, static_folder="static", static_url_path="")
    app.config.from_object(config_obj)
    logging.basicConfig(level=logging.INFO)
    app.extensions["ag"] = Contenedor(app.config, notificador)

    from .api import api_bp
    app.register_blueprint(api_bp, url_prefix="/api/v1")

    @app.before_request
    def forzar_https():
        if app.config["FORCE_HTTPS"] and request.path != "/api/v1/health":
            proto = request.headers.get("X-Forwarded-Proto", request.scheme)
            if proto != "https":
                return redirect(request.url.replace("http://", "https://", 1), code=301)

    @app.before_request
    def recordatorios_automaticos():
        # Como máximo una vez por hora, mientras la app recibe visitas (en pruebas no se ejecuta solo).
        if not app.config.get("TESTING") and request.path.startswith("/api/"):
            app.extensions["ag"].recordatorios.tal_vez_en_segundo_plano()

    @app.after_request
    def cabeceras_seguridad(resp):
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "SAMEORIGIN"
        resp.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        if app.config["FORCE_HTTPS"]:
            resp.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return resp

    @app.errorhandler(DominioError)
    def error_dominio(e):
        return jsonify(error=e.codigo, mensaje=str(e)), e.status

    @app.errorhandler(404)
    def no_encontrado(e):
        if request.path.startswith("/api/"):
            return jsonify(error="no_encontrado", mensaje="Recurso no encontrado."), 404
        return send_from_directory(app.static_folder, "index.html")

    @app.errorhandler(500)
    def error_interno(e):
        return jsonify(error="error_interno", mensaje="Ocurrió un error inesperado."), 500

    @app.get("/")
    def inicio():
        return send_from_directory(app.static_folder, "index.html")

    return app
