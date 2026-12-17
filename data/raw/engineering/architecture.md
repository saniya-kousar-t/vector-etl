# System Architecture
The platform uses a microservices design. Services talk through a message queue and a REST gateway.

Data is stored in PostgreSQL for transactions and Redis for caching.
The search service indexes documents nightly. Logs go to a central log store with 30 day retention.