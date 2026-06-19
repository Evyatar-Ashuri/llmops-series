# Create a new migration
alembic revision --autogenerate -m "add chat sessions table"


# Apply the migration to the database
alembic upgrade head


# ------------------------------------------------------------

# Docker - Create a new migration
docker-compose exec app alembic revision --autogenerate -m "add chat sessions"


# Docker - Apply the migration to the database
docker-compose exec app alembic upgrade head