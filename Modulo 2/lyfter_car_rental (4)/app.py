"""
app.py
API REST de Lyfter Car Rental (Tarea 3).

Endpoints:
  Creacion
    POST   /users
    POST   /cars
    POST   /rentals
  Modificacion
    PATCH  /cars/<car_id>/status
    PATCH  /users/<user_id>/status
    PATCH  /rentals/<rental_id>/complete
    PATCH  /rentals/<rental_id>/status
    PATCH  /users/<user_id>/flag-delinquent
  Listado (todos aceptan filtros via query params)
    GET    /users?username=...&status=...
    GET    /cars?model=...&status=...
    GET    /rentals?status=...&user_id=...&car_id=...
"""

from flask import Flask, request, jsonify
import psycopg2
from repositories import cars_repository, rentals_repository, users_repository

app = Flask(__name__)

VALID_USER_STATUSES = {"active", "inactive", "suspended", "delinquent"}
VALID_CAR_STATUSES = {"available", "rented", "disabled", "maintenance"}
VALID_RENTAL_STATUSES = {"active", "completed", "cancelled"}


def error(message, status_code=400):
    return jsonify({"error": message}), status_code


def is_valid_status(status, valid_statuses):
    return isinstance(status, str) and status in valid_statuses


def invalid_status(valid_statuses):
    return error(f"status debe ser uno de: {sorted(valid_statuses)}")


def close_rental(rental_id, new_status):
    """Logica comun de /complete y /status para un alquiler."""
    rental = rentals_repository.find_by_id(rental_id)
    if not rental:
        return error("Alquiler no existe", 404)
    if rental["status"] != "active":
        return error(f"El alquiler ya esta en estado '{rental['status']}'", 409)
    if new_status == "active":
        return error("El alquiler ya esta en estado 'active'", 409)

    updated = rentals_repository.close(rental_id, new_status)
    if not updated:
        return error("El alquiler ya no esta activo", 409)
    return jsonify(updated)


# =====================================================================
# CREACION
# =====================================================================

@app.route("/users", methods=["POST"])
def create_user():
    data = request.get_json(force=True, silent=True) or {}
    required = ["full_name", "email", "username", "password", "birth_date"]
    missing = [f for f in required if not data.get(f)]
    if missing:
        return error(f"Campos faltantes: {', '.join(missing)}")

    status = data.get("status")
    if status is not None and not is_valid_status(status, VALID_USER_STATUSES):
        return invalid_status(VALID_USER_STATUSES)

    try:
        row = users_repository.create(
            data["full_name"], data["email"], data["username"], data["password"],
            data["birth_date"], status,
        )
        return jsonify(row), 201
    except psycopg2.errors.UniqueViolation:
        return error("El email o username ya existe", 409)
    except Exception as e:
        return error(str(e), 500)


@app.route("/cars", methods=["POST"])
def create_car():
    data = request.get_json(force=True, silent=True) or {}
    required = ["brand", "model", "manufacture_year"]
    missing = [f for f in required if not data.get(f)]
    if missing:
        return error(f"Campos faltantes: {', '.join(missing)}")

    status = data.get("status")
    if status is not None and not is_valid_status(status, VALID_CAR_STATUSES):
        return invalid_status(VALID_CAR_STATUSES)

    try:
        row = cars_repository.create(
            data["brand"], data["model"], data["manufacture_year"], status
        )
        return jsonify(row), 201
    except Exception as e:
        return error(str(e), 500)


@app.route("/rentals", methods=["POST"])
def create_rental():
    data = request.get_json(force=True, silent=True) or {}
    user_id = data.get("user_id")
    car_id = data.get("car_id")
    if not user_id or not car_id:
        return error("Se requiere user_id y car_id")

    user = users_repository.find_by_id(user_id)
    if not user:
        return error("Usuario no existe", 404)
    if user["status"] in ("suspended", "delinquent"):
        return error(f"El usuario tiene estado '{user['status']}' y no puede alquilar", 409)

    car = cars_repository.find_by_id(car_id)
    if not car:
        return error("Auto no existe", 404)
    if car["status"] != "available":
        return error(f"El auto no esta disponible (estado actual: {car['status']})", 409)

    try:
        rental = rentals_repository.create(user_id, car_id)
        if not rental:
            return error("El auto ya no esta disponible", 409)
        return jsonify(rental), 201
    except Exception as e:
        return error(str(e), 500)


# =====================================================================
# MODIFICACION
# =====================================================================

@app.route("/cars/<int:car_id>/status", methods=["PATCH"])
def update_car_status(car_id):
    data = request.get_json(force=True, silent=True) or {}
    new_status = data.get("status")
    if not is_valid_status(new_status, VALID_CAR_STATUSES):
        return invalid_status(VALID_CAR_STATUSES)

    car = cars_repository.find_by_id(car_id)
    if not car:
        return error("Auto no existe", 404)

    # Regla de negocio: no se puede deshabilitar un auto que esta alquilado
    if new_status == "disabled" and car["status"] == "rented":
        return error("No se puede deshabilitar un auto que esta actualmente alquilado", 409)

    row = cars_repository.update_status(car_id, new_status)
    return jsonify(row)


@app.route("/cars/<int:car_id>/disable", methods=["PATCH"])
def disable_car(car_id):
    """Endpoint dedicado (Tarea 2, punto 7): deshabilita un auto del alquiler."""
    car = cars_repository.find_by_id(car_id)
    if not car:
        return error("Auto no existe", 404)
    if car["status"] == "rented":
        return error("No se puede deshabilitar un auto que esta actualmente alquilado", 409)

    row = cars_repository.update_status(car_id, "disabled")
    return jsonify(row)


@app.route("/users/<int:user_id>/status", methods=["PATCH"])
def update_user_status(user_id):
    data = request.get_json(force=True, silent=True) or {}
    new_status = data.get("status")
    if not is_valid_status(new_status, VALID_USER_STATUSES):
        return invalid_status(VALID_USER_STATUSES)

    row = users_repository.update_status(user_id, new_status)
    if not row:
        return error("Usuario no existe", 404)
    return jsonify(row)


@app.route("/users/<int:user_id>/flag-delinquent", methods=["PATCH"])
def flag_user_delinquent(user_id):
    row = users_repository.update_status(user_id, "delinquent")
    if not row:
        return error("Usuario no existe", 404)
    return jsonify(row)


@app.route("/rentals/<int:rental_id>/complete", methods=["PATCH"])
def complete_rental(rental_id):
    """Confirma la devolucion: auto -> available, alquiler -> completed + return_date."""
    return close_rental(rental_id, "completed")


@app.route("/rentals/<int:rental_id>/status", methods=["PATCH"])
def update_rental_status(rental_id):
    data = request.get_json(force=True, silent=True) or {}
    new_status = data.get("status")
    if not is_valid_status(new_status, VALID_RENTAL_STATUSES):
        return invalid_status(VALID_RENTAL_STATUSES)
    return close_rental(rental_id, new_status)


# =====================================================================
# LISTADO (con filtros dinamicos por query params)
# =====================================================================

@app.route("/users", methods=["GET"])
def list_users():
    return jsonify(users_repository.list_filtered(request.args.to_dict()))


@app.route("/cars", methods=["GET"])
def list_cars():
    return jsonify(cars_repository.list_filtered(request.args.to_dict()))


@app.route("/rentals", methods=["GET"])
def list_rentals():
    return jsonify(rentals_repository.list_filtered(request.args.to_dict()))


@app.route("/cars/rented", methods=["GET"])
def list_rented_cars():
    return jsonify(cars_repository.list_by_status("rented"))


@app.route("/cars/available", methods=["GET"])
def list_available_cars():
    return jsonify(cars_repository.list_by_status("available"))


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
