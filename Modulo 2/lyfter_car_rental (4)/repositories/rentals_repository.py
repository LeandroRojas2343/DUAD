"""
Acceso a datos de la tabla rentals.
Las operaciones que tambien cambian el auto van en una sola transaccion,
para que el alquiler y el auto nunca queden desincronizados.
"""

import db

FILTERABLE_COLUMNS = {"rental_id", "user_id", "car_id", "status", "rental_date", "return_date"}


def create(user_id, car_id):
    """
    Marca el auto como rented y crea el alquiler.
    Devuelve None si el auto ya no esta disponible.
    """
    with db.transaction() as cur:
        cur.execute(
            "UPDATE cars SET status = 'rented' WHERE car_id = %s AND status = 'available'",
            (car_id,),
        )
        if cur.rowcount == 0:
            return None
        cur.execute(
            "INSERT INTO rentals (user_id, car_id, status) VALUES (%s, %s, 'active') RETURNING *",
            (user_id, car_id),
        )
        return cur.fetchone()


def find_by_id(rental_id):
    return db.run_query("SELECT * FROM rentals WHERE rental_id = %s", (rental_id,), fetch_one=True)


def close(rental_id, new_status):
    """
    Cierra un alquiler activo como 'completed' o 'cancelled' y libera el auto.
    Solo 'completed' llena return_date (un cancelado no tiene devolucion).
    Devuelve None si el alquiler no existe o ya no esta activo.
    """
    with db.transaction() as cur:
        cur.execute(
            """
            UPDATE rentals
            SET status = %s,
                return_date = CASE WHEN %s = 'completed' THEN CURRENT_TIMESTAMP ELSE return_date END
            WHERE rental_id = %s AND status = 'active'
            RETURNING *
            """,
            (new_status, new_status, rental_id),
        )
        rental = cur.fetchone()
        if rental:
            # Si el auto se paso a otro estado (ej. maintenance), se respeta
            cur.execute(
                "UPDATE cars SET status = 'available' WHERE car_id = %s AND status = 'rented'",
                (rental["car_id"],),
            )
        return rental


def list_filtered(filters):
    query, params = db.build_filtered_select(
        "rentals", filters, FILTERABLE_COLUMNS, order_by="rental_id"
    )
    return db.run_query(query, params)
