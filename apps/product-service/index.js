require('dotenv').config();
const express = require('express');
const { Pool } = require('pg');
const cors = require('cors');

const app = express();
app.use(express.json());
app.use(cors());

// Use SQLite-compatible in-memory store when no DB configured (for local dev without Postgres)
let pool = null;
const USE_DB = process.env.DATABASE_URL && process.env.DATABASE_URL.startsWith('postgresql');

if (USE_DB) {
  pool = new Pool({ connectionString: process.env.DATABASE_URL });
  pool.query(`
    CREATE TABLE IF NOT EXISTS products (
      id         SERIAL PRIMARY KEY,
      name       VARCHAR(200) NOT NULL,
      description TEXT,
      price      DECIMAL(10,2) NOT NULL,
      stock      INTEGER DEFAULT 0,
      category   VARCHAR(100),
      created_at TIMESTAMP DEFAULT NOW()
    )
  `).catch(console.error);
}

// In-memory fallback for local testing
let memProducts = [];
let memId = 1;

// ── Routes ────────────────────────────────────────────────────────────────────

app.get('/health', (req, res) => {
  res.json({ status: 'ok', service: 'product-service', version: '1.0.0' });
});

app.get('/products', async (req, res) => {
  try {
    if (USE_DB) {
      const { rows } = await pool.query('SELECT * FROM products ORDER BY id');
      return res.json({ products: rows, total: rows.length });
    }
    res.json({ products: memProducts, total: memProducts.length });
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.get('/products/:id', async (req, res) => {
  try {
    const id = parseInt(req.params.id);
    if (USE_DB) {
      const { rows } = await pool.query('SELECT * FROM products WHERE id=$1', [id]);
      if (!rows.length) return res.status(404).json({ error: 'Product not found' });
      return res.json(rows[0]);
    }
    const product = memProducts.find(p => p.id === id);
    if (!product) return res.status(404).json({ error: 'Product not found' });
    res.json(product);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.post('/products', async (req, res) => {
  try {
    const { name, description, price, stock, category } = req.body;
    if (!name || price === undefined) {
      return res.status(400).json({ error: 'name and price are required' });
    }
    if (USE_DB) {
      const { rows } = await pool.query(
        'INSERT INTO products (name, description, price, stock, category) VALUES($1,$2,$3,$4,$5) RETURNING *',
        [name, description || '', price, stock || 0, category || 'general']
      );
      return res.status(201).json(rows[0]);
    }
    const product = { id: memId++, name, description: description || '', price, stock: stock || 0, category: category || 'general', created_at: new Date().toISOString() };
    memProducts.push(product);
    res.status(201).json(product);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.put('/products/:id', async (req, res) => {
  try {
    const id = parseInt(req.params.id);
    const { name, description, price, stock, category } = req.body;
    if (USE_DB) {
      const { rows } = await pool.query(
        'UPDATE products SET name=$1, description=$2, price=$3, stock=$4, category=$5 WHERE id=$6 RETURNING *',
        [name, description, price, stock, category, id]
      );
      if (!rows.length) return res.status(404).json({ error: 'Product not found' });
      return res.json(rows[0]);
    }
    const idx = memProducts.findIndex(p => p.id === id);
    if (idx === -1) return res.status(404).json({ error: 'Product not found' });
    memProducts[idx] = { ...memProducts[idx], name, description, price, stock, category };
    res.json(memProducts[idx]);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.delete('/products/:id', async (req, res) => {
  try {
    const id = parseInt(req.params.id);
    if (USE_DB) {
      const { rows } = await pool.query('DELETE FROM products WHERE id=$1 RETURNING id', [id]);
      if (!rows.length) return res.status(404).json({ error: 'Product not found' });
      return res.json({ message: `Product ${id} deleted` });
    }
    const idx = memProducts.findIndex(p => p.id === id);
    if (idx === -1) return res.status(404).json({ error: 'Product not found' });
    memProducts.splice(idx, 1);
    res.json({ message: `Product ${id} deleted` });
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

const PORT = process.env.PORT || 5002;
app.listen(PORT, () => console.log(`product-service running on port ${PORT}`));

module.exports = app;
