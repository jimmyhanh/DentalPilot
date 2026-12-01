"""Offline additive migration runner; stop application and back up first."""
from main import Base, engine
from sqlalchemy import text
def upgrade():
    with engine.begin() as c:
        c.execute(text("CREATE TABLE IF NOT EXISTS dental_schema_version (version INTEGER PRIMARY KEY)"))
        if c.execute(text("SELECT version FROM dental_schema_version WHERE version=8")).first(): return
        Base.metadata.create_all(c)
        if engine.dialect.name=="postgresql":
            for table in ("catalog_v8","plans_v8"):
                c.execute(text(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY"))
                c.execute(text(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY"))
                c.execute(text(f"DROP POLICY IF EXISTS tenant_policy ON {table}"))
                c.execute(text(f"CREATE POLICY tenant_policy ON {table} USING (tenant_id = current_setting('app.tenant', true)) WITH CHECK (tenant_id = current_setting('app.tenant', true))"))
        c.execute(text("INSERT INTO dental_schema_version(version) VALUES (8)"))
if __name__=="__main__": upgrade()
