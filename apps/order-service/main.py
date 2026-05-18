import os
import json
import redis
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, text
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime
from dotenv import load_dotenv
from typing import Optional

load_dotenv()

app = FastAPI(
    title="Order Service",
    description="E-Commerce Order Management Service",
    version="1.0.0"
)

DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///orders.db')
REDIS_URL    = os.getenv('REDIS_URL', 'redis://localhost:6379')

engine       = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if 'sqlite' in DATABASE_URL else {})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base         = declarative_base()

# Redis connection (optional — gracefully degrades if not available)
try:
    r = redis.from_url(REDIS_URL, decode_responses=True, socket_connect_timeout=2)
    r.ping()
    REDIS_AVAILABLE = True
except Exception:
    r = None
    REDIS_AVAILABLE = False


# ── Models ─────────────────────────────────────────────────────────────────────

class Order(Base):
    __tablename__ = 'orders'
    id         = Column(Integer, primary_key=True, index=True)
    user_id    = Column(Integer, nullable=False)
    product_id = Column(Integer, nullable=False)
    quantity   = Column(Integer, default=1)
    total      = Column(Float, nullable=False)
    status     = Column(String(50), default='pending')
    created_at = Column(DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'product_id': self.product_id,
            'quantity': self.quantity,
            'total': self.total,
            'status': self.status,
            'created_at': self.created_at.isoformat()
        }


Base.metadata.create_all(bind=engine)


# ── Schemas ────────────────────────────────────────────────────────────────────

class OrderCreate(BaseModel):
    user_id:    int   = Field(..., gt=0)
    product_id: int   = Field(..., gt=0)
    quantity:   int   = Field(default=1, gt=0)
    total:      float = Field(..., gt=0)

class OrderStatusUpdate(BaseModel):
    status: str = Field(..., pattern='^(pending|confirmed|shipped|delivered|cancelled)$')


# ── Routes ─────────────────────────────────────────────────────────────────────

@app.get('/health')
def health():
    return {
        'status': 'ok',
        'service': 'order-service',
        'version': '1.0.0',
        'redis': REDIS_AVAILABLE
    }


@app.get('/orders')
def list_orders():
    # Try cache first
    if REDIS_AVAILABLE:
        cached = r.get('orders:all')
        if cached:
            return json.loads(cached)

    db = SessionLocal()
    try:
        orders = db.query(Order).order_by(Order.id).all()
        result = {'orders': [o.to_dict() for o in orders], 'total': len(orders)}
        if REDIS_AVAILABLE:
            r.setex('orders:all', 30, json.dumps(result))
        return result
    finally:
        db.close()


@app.get('/orders/{order_id}')
def get_order(order_id: int):
    db = SessionLocal()
    try:
        order = db.query(Order).filter(Order.id == order_id).first()
        if not order:
            raise HTTPException(status_code=404, detail='Order not found')
        return order.to_dict()
    finally:
        db.close()


@app.get('/orders/user/{user_id}')
def get_orders_by_user(user_id: int):
    db = SessionLocal()
    try:
        orders = db.query(Order).filter(Order.user_id == user_id).all()
        return {'orders': [o.to_dict() for o in orders], 'total': len(orders)}
    finally:
        db.close()


@app.post('/orders', status_code=201)
def create_order(order: OrderCreate):
    db = SessionLocal()
    try:
        db_order = Order(
            user_id=order.user_id,
            product_id=order.product_id,
            quantity=order.quantity,
            total=order.total,
            status='pending'
        )
        db.add(db_order)
        db.commit()
        db.refresh(db_order)
        # Invalidate cache
        if REDIS_AVAILABLE:
            r.delete('orders:all')
        return db_order.to_dict()
    finally:
        db.close()


@app.put('/orders/{order_id}/status')
def update_order_status(order_id: int, update: OrderStatusUpdate):
    db = SessionLocal()
    try:
        order = db.query(Order).filter(Order.id == order_id).first()
        if not order:
            raise HTTPException(status_code=404, detail='Order not found')
        order.status = update.status
        db.commit()
        db.refresh(order)
        if REDIS_AVAILABLE:
            r.delete('orders:all')
        return order.to_dict()
    finally:
        db.close()


@app.delete('/orders/{order_id}')
def delete_order(order_id: int):
    db = SessionLocal()
    try:
        order = db.query(Order).filter(Order.id == order_id).first()
        if not order:
            raise HTTPException(status_code=404, detail='Order not found')
        db.delete(order)
        db.commit()
        if REDIS_AVAILABLE:
            r.delete('orders:all')
        return {'message': f'Order {order_id} deleted'}
    finally:
        db.close()


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=5003)
