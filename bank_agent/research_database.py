"""Ephemeral research DB privileges in the owned synthetic PostgreSQL fixture only."""
from contextlib import contextmanager
import os
import secrets
import uuid
import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo
from .operator import owned_connection


@contextmanager
def research_database_role(*,socket_dir,schema,sandbox):
    # Existing boundary rejects remote/nonowned socket paths and nonowned schemas.
    admin=owned_connection(socket_dir,schema,sandbox=sandbox,environ=os.environ)
    role='research_'+uuid.uuid4().hex
    password=secrets.token_urlsafe(32)
    name=sql.Identifier(role);namespace=sql.Identifier(schema)
    created=False
    try:
        with psycopg.connect(admin) as con:
            con.execute(sql.SQL('''CREATE ROLE {} LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
                NOINHERIT NOREPLICATION NOBYPASSRLS CONNECTION LIMIT 8 PASSWORD {}''').format(name,sql.Literal(password)))
            con.execute(sql.SQL('GRANT USAGE ON SCHEMA {} TO {}').format(namespace,name))
            read=['tenant_security','membership','permission','resource','research_run','evidence',
                  'review_fact','fact_coverage','proposal_reservation','review_receipt','proposal','action','approval']
            for table in read:
                con.execute(sql.SQL('GRANT SELECT ON {}.{} TO {}').format(namespace,sql.Identifier(table),name))
            for table in ['proposal','proposal_reservation','review_receipt']:
                con.execute(sql.SQL('GRANT INSERT ON {}.{} TO {}').format(namespace,sql.Identifier(table),name))
            for table,column in [('tenant_security','epoch'),('resource','lock_marker'),
                    ('research_run','lock_marker'),('proposal','superseded'),('approval','revoked'),
                    ('proposal_reservation','context_bytes')]:
                con.execute(sql.SQL('GRANT UPDATE ({}) ON {}.{} TO {}').format(sql.Identifier(column),namespace,sql.Identifier(table),name))
        created=True
        yield make_conninfo(host=socket_dir,port='5432',user=role,dbname='postgres',
            password=password,connect_timeout='2',sslmode='disable')
    finally:
        if created:
            # Only the freshly created UUID role. Caller closes its service and
            # connections first; never terminate someone else's DB sessions.
            with psycopg.connect(admin) as con:
                con.execute(sql.SQL('DROP OWNED BY {}').format(name))
                con.execute(sql.SQL('DROP ROLE {}').format(name))
