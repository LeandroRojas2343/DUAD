"""Acceso a datos de la tabla users."""

import db

# Columnas que se pueden devolver al cliente (nunca password)
SAFE_COLUMNS = ["user_id", "full_name", "email", "username", "birth_date", "status", "created_at"]
FILTERABLE_COLUMNS = {"user_id", "full_name", "email", "username", "status", "birth_date"}
_RETURNING = ", ".join(SAFE_COLUMNS)


def create(full_name, email, username, password, birth_date, status=None):
    return db.run_query(
        f"""
        INSERT INTO users (full_name, email, username, password, birth_date, status)
        VALUES (%s, %s, %s, %s, %s, COALESCE(%s, 'active'))
        RETURNING {_RETURNING}
        """,
        (full_name, email, username, password, birth_date, status),
        fetch_one=True,
    )


def find_by_id(user_id):
    return db.run_query(
        f"SELECT {_RETURNING} FROM users WHERE user_id = %s", (user_id,), fetch_one=True
    )


def update_status(user_id, status):
    """Devuelve el usuario actualizado, o None si no existe."""
    return db.run_query(
        f"UPDATE users SET status = %s WHERE user_id = %s RETURNING {_RETURNING}",
        (status, user_id), fetch_one=True,
    )


def list_filtered(filters):
    query, params = db.build_filtered_select(
        "users", filters, FILTERABLE_COLUMNS, order_by="user_id", select_columns=SAFE_COLUMNS
    )
    return db.run_query(query, params)
