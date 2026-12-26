"""Acceso a datos de la tabla cars."""

import db

FILTERABLE_COLUMNS = {"car_id", "brand", "model", "manufacture_year", "status"}


def create(brand, model, manufacture_year, status=None):
    return db.run_query(
        """
        INSERT INTO cars (brand, model, manufacture_year, status)
        VALUES (%s, %s, %s, COALESCE(%s, 'available'))
        RETURNING *
        """,
        (brand, model, manufacture_year, status),
        fetch_one=True,
    )


def find_by_id(car_id):
    return db.run_query("SELECT * FROM cars WHERE car_id = %s", (car_id,), fetch_one=True)


def update_status(car_id, status):
    return db.run_query(
        "UPDATE cars SET status = %s WHERE car_id = %s RETURNING *",
        (status, car_id), fetch_one=True,
    )


def list_by_status(status):
    return db.run_query("SELECT * FROM cars WHERE status = %s ORDER BY car_id", (status,))


def list_filtered(filters):
    query, params = db.build_filtered_select("cars", filters, FILTERABLE_COLUMNS, order_by="car_id")
    return db.run_query(query, params)
