from pathlib import Path

import duckdb

root = Path(__file__).resolve().parent.parent
raw_data = root / "raw_data" / "official"
db_path = root / "project" / "raw.duckdb"

tables = {
    ("jaffle_shop", "customers"): "jaffle_shop_customers.csv",
    ("jaffle_shop", "orders"): "jaffle_shop_orders.csv",
    ("stripe", "payment"): "stripe_payments.csv",
}

con = duckdb.connect(str(db_path))
for (schema, table), csv_name in tables.items():
    csv_path = (raw_data / csv_name).as_posix()
    con.execute(f"create schema if not exists {schema}")
    con.execute(
        f"create or replace table {schema}.{table} as "
        f"select * from read_csv_auto('{csv_path}', normalize_names=true)"
    )
    count = con.execute(f"select count(*) from {schema}.{table}").fetchone()[0]
    print(f"raw.{schema}.{table}: {count} righe")
con.close()
