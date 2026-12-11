PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS hubs (
    id INTEGER PRIMARY KEY,
    code TEXT NOT NULL COLLATE NOCASE UNIQUE CHECK(length(code) BETWEEN 1 AND 24),
    name TEXT NOT NULL CHECK(length(trim(name)) BETWEEN 1 AND 80),
    capacity INTEGER NOT NULL CHECK(capacity >= 1),
    version INTEGER NOT NULL DEFAULT 1 CHECK(version >= 1),
    archived INTEGER NOT NULL DEFAULT 0 CHECK(archived IN (0, 1))
) STRICT;

-- A projection of operational data for reporting. No customer or payment details.
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY,
    hub_id INTEGER NOT NULL REFERENCES hubs(id) ON DELETE RESTRICT,
    placed_at TEXT NOT NULL CHECK(datetime(placed_at) IS NOT NULL),
    status TEXT NOT NULL CHECK(status IN ('pending', 'confirmed', 'preparing', 'ready',
        'out_for_delivery', 'delivered', 'rejected', 'cancelled', 'failed')),
    total_due_vnd INTEGER CHECK(total_due_vnd >= 0)
) STRICT;

CREATE TABLE IF NOT EXISTS deliveries (
    order_id INTEGER PRIMARY KEY REFERENCES orders(id) ON DELETE RESTRICT,
    picked_up_at TEXT NOT NULL CHECK(datetime(picked_up_at) IS NOT NULL),
    completed_at TEXT NOT NULL CHECK(datetime(completed_at) IS NOT NULL
        AND julianday(completed_at) >= julianday(picked_up_at)),
    outcome TEXT NOT NULL CHECK(outcome IN ('delivered', 'failed'))
) STRICT;

CREATE INDEX IF NOT EXISTS orders_period_hub ON orders(placed_at, hub_id);
CREATE INDEX IF NOT EXISTS deliveries_period ON deliveries(completed_at);
