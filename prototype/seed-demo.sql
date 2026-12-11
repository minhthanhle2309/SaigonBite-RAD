-- Entirely synthetic records for 10–11 December 2026 in Asia/Ho_Chi_Minh.
-- Initialization uses a new, empty database; this script never overwrites records.
INSERT INTO hubs (id, code, name, capacity) VALUES
    (1, 'D1', 'District 1 Kitchen', 20),
    (2, 'D7', 'District 7 Kitchen', 12);

INSERT INTO orders (id, hub_id, placed_at, status, total_due_vnd) VALUES
    (101, 1, '2026-12-10 11:15:00', 'delivered', 120000),
    (102, 1, '2026-12-10 12:05:00', 'failed', 85000),
    (103, 2, '2026-12-11 10:55:00', 'delivered', 95000),
    (104, 2, '2026-12-11 11:40:00', 'pending', 70000),
    (105, 2, '2026-12-11 12:10:00', 'rejected', 60000);

INSERT INTO deliveries (order_id, picked_up_at, completed_at, outcome) VALUES
    (101, '2026-12-10 11:30:00', '2026-12-10 11:50:00', 'delivered'),
    (102, '2026-12-10 12:18:00', '2026-12-10 12:48:00', 'failed'),
    (103, '2026-12-11 11:10:00', '2026-12-11 11:35:00', 'delivered');
