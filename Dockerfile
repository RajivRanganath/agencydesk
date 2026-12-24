# One image with the built frontend, the API and PostgreSQL, made for a throwaway public demo.
# The data is put back to the sample data on every start.

FROM node:22-slim AS frontend
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.13-slim
# create_main_cluster=false: the package would otherwise make a database we never use
RUN apt-get update \
    && apt-get install -y --no-install-recommends postgresql-common \
    && echo "create_main_cluster = false" >> /etc/postgresql-common/createcluster.conf \
    && apt-get install -y --no-install-recommends postgresql-17 \
    && rm -rf /var/lib/apt/lists/*
ENV PATH=/usr/lib/postgresql/17/bin:$PATH PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

COPY backend/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

# PostgreSQL refuses to run as root, and Hugging Face runs containers as uid 1000
RUN useradd -m -u 1000 app
USER app
WORKDIR /home/app/backend
COPY --chown=app backend/ ./
COPY --chown=app --from=frontend /frontend/dist ./static
COPY --chown=app deploy/start.sh /home/app/start.sh

# A database with the migrations applied and no rows, copied into place on every start.
# Doing the slow work here keeps starts short on small free servers.
ENV DATABASE_URL=postgresql:///agencydesk?host=/tmp/agencydesk
RUN python -m compileall -q . \
    && mkdir /tmp/agencydesk \
    && initdb -D /home/app/pgtemplate -U app --auth=trust --encoding=UTF8 --locale=C.UTF-8 >/dev/null \
    && pg_ctl start -w -D /home/app/pgtemplate -o "-k /tmp/agencydesk -c listen_addresses=''" >/dev/null \
    && createdb -h /tmp/agencydesk agencydesk \
    && alembic upgrade head \
    && pg_ctl stop -w -D /home/app/pgtemplate \
    && rm -rf /tmp/agencydesk

ENV DEMO_MODE=1 PORT=7860
EXPOSE 7860
CMD ["sh", "/home/app/start.sh"]
