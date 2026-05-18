# DevOps E-Commerce Project

A production-grade microservices e-commerce backend with a complete CI/CD pipeline.

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                     GitHub Actions                       │
│         CI: Build → Test → SonarQube → Trivy → ECR      │
│         CD: Helm Deploy → EKS                            │
└─────────────────────────────────────────────────────────┘
                          │
              ┌───────────┼───────────┐
              ▼           ▼           ▼
       user-service  product-service  order-service
       (Flask:5001)  (Node:5002)      (FastAPI:5003)
              │           │           │
              └───────────┼───────────┘
                          ▼
                   PostgreSQL (RDS)
                   Redis (ElastiCache)
```

## Services

| Service | Language | Port | Description |
|---|---|---|---|
| user-service | Python Flask | 5001 | User registration, login, JWT auth |
| product-service | Node.js Express | 5002 | Product catalog, inventory |
| order-service | Python FastAPI | 5003 | Order management with Redis cache |

## Tech Stack

- **CI/CD**: GitHub Actions
- **Containers**: Docker (multi-stage builds)
- **Security**: Trivy (image scan) + SonarQube (code quality)
- **Registry**: Amazon ECR
- **Infrastructure**: Terraform (VPC, EKS, RDS, ElastiCache, IAM)
- **Orchestration**: Kubernetes (EKS) + Helm
- **Monitoring**: Prometheus + Grafana
- **Database**: PostgreSQL (RDS) + Redis (ElastiCache)

## Quick Start (Local)

```bash
# Clone the repo
git clone https://github.com/YOUR_USERNAME/devops-ecommerce.git
cd devops-ecommerce

# Start all services
docker compose up --build -d

# Test user-service
curl -X POST http://localhost:5001/register \
  -H "Content-Type: application/json" \
  -d '{"name":"John","email":"john@test.com","password":"pass123"}'

# Test product-service
curl -X POST http://localhost:5002/products \
  -H "Content-Type: application/json" \
  -d '{"name":"Laptop","price":999.99,"stock":50}'

# Test order-service
curl -X POST http://localhost:5003/orders \
  -H "Content-Type: application/json" \
  -d '{"user_id":1,"product_id":1,"quantity":1,"total":999.99}'

# Tear down
docker compose down -v
```

## API Endpoints

### user-service (port 5001)
| Method | Endpoint | Description |
|---|---|---|
| GET | /health | Health check |
| POST | /register | Register new user |
| POST | /login | Login, returns JWT |
| GET | /users | List all users |
| GET | /users/:id | Get user by ID |
| DELETE | /users/:id | Delete user |

### product-service (port 5002)
| Method | Endpoint | Description |
|---|---|---|
| GET | /health | Health check |
| GET | /products | List all products |
| GET | /products/:id | Get product by ID |
| POST | /products | Create product |
| PUT | /products/:id | Update product |
| DELETE | /products/:id | Delete product |

### order-service (port 5003)
| Method | Endpoint | Description |
|---|---|---|
| GET | /health | Health check |
| GET | /orders | List all orders (cached) |
| GET | /orders/:id | Get order by ID |
| GET | /orders/user/:id | Get orders by user |
| POST | /orders | Create order |
| PUT | /orders/:id/status | Update order status |
| DELETE | /orders/:id | Delete order |

## Project Structure

```
devops-ecommerce/
├── apps/
│   ├── user-service/       # Python Flask
│   ├── product-service/    # Node.js Express
│   └── order-service/      # Python FastAPI
├── .github/workflows/      # CI/CD pipelines (added by DevOps)
├── helm/                   # Helm chart (added by DevOps)
├── terraform/              # Infrastructure as Code (added by DevOps)
├── k8s/                    # Kubernetes manifests (added by DevOps)
├── monitoring/             # Prometheus + Grafana configs (added by DevOps)
├── docker-compose.yml      # Local development
└── README.md
```
