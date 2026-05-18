const request = require('supertest');
const app = require('../index');

describe('Product Service', () => {
  test('GET /health returns ok', async () => {
    const res = await request(app).get('/health');
    expect(res.statusCode).toBe(200);
    expect(res.body.status).toBe('ok');
    expect(res.body.service).toBe('product-service');
  });

  test('GET /products returns empty array initially', async () => {
    const res = await request(app).get('/products');
    expect(res.statusCode).toBe(200);
    expect(res.body.products).toBeDefined();
    expect(Array.isArray(res.body.products)).toBe(true);
  });

  test('POST /products creates a product', async () => {
    const res = await request(app).post('/products').send({
      name: 'Laptop',
      description: 'A powerful laptop',
      price: 999.99,
      stock: 50,
      category: 'electronics'
    });
    expect(res.statusCode).toBe(201);
    expect(res.body.name).toBe('Laptop');
    expect(res.body.price).toBe(999.99);
  });

  test('POST /products returns 400 without required fields', async () => {
    const res = await request(app).post('/products').send({ description: 'no name' });
    expect(res.statusCode).toBe(400);
  });

  test('GET /products/:id returns 404 for missing product', async () => {
    const res = await request(app).get('/products/99999');
    expect(res.statusCode).toBe(404);
  });

  test('GET /products/:id returns created product', async () => {
    const created = await request(app).post('/products').send({
      name: 'Phone', price: 499.99, stock: 10
    });
    const res = await request(app).get(`/products/${created.body.id}`);
    expect(res.statusCode).toBe(200);
    expect(res.body.name).toBe('Phone');
  });
});
