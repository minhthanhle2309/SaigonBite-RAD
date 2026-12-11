-- Synthetic catalog and workflow fields. Existing reporting rows are retained.
CREATE TABLE IF NOT EXISTS demo_menu (
    hub_id INTEGER NOT NULL REFERENCES hubs(id),
    item_code TEXT NOT NULL,
    item_name TEXT NOT NULL,
    unit_price_vnd INTEGER NOT NULL CHECK(unit_price_vnd > 0),
    PRIMARY KEY(hub_id, item_code)
) STRICT;

CREATE TABLE IF NOT EXISTS order_details (
    order_id INTEGER PRIMARY KEY REFERENCES orders(id),
    customer TEXT NOT NULL,
    client_request_id TEXT NOT NULL,
    item_code TEXT NOT NULL,
    item_name TEXT NOT NULL,
    unit_price_vnd INTEGER NOT NULL CHECK(unit_price_vnd > 0),
    quantity INTEGER NOT NULL CHECK(quantity BETWEEN 1 AND 20),
    address TEXT NOT NULL,
    payment_method TEXT NOT NULL CHECK(payment_method = 'COD'),
    cash_collected_vnd INTEGER CHECK(cash_collected_vnd >= 0),
    shipper TEXT,
    pickup_at TEXT,
    version INTEGER NOT NULL DEFAULT 1 CHECK(version > 0),
    UNIQUE(customer, client_request_id)
) STRICT;

CREATE TABLE IF NOT EXISTS order_milestones (
    order_id INTEGER NOT NULL REFERENCES orders(id),
    version INTEGER NOT NULL,
    state TEXT NOT NULL,
    occurred_at TEXT NOT NULL,
    reason TEXT,
    PRIMARY KEY(order_id, version)
) STRICT;

INSERT OR IGNORE INTO demo_menu VALUES
    (1, 'RICE', 'Lemongrass chicken rice', 65000),
    (1, 'NOODLES', 'Roasted mushroom noodles', 55000),
    (2, 'RICE', 'Lemongrass chicken rice', 65000);

PRAGMA user_version = 2;
