CREATE TABLE IF NOT EXISTS consumption (
  id INTEGER PRIMARY KEY,
  product_id INTEGER NOT NULL,
  amount_g REAL NOT NULL,
  consumed_on TEXT NOT NULL,
  created_at TEXT NOT NULL,
  FOREIGN KEY(product_id) REFERENCES products(id) ON DELETE CASCADE
);
