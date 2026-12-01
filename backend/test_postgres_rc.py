import os, pytest
from sqlalchemy import create_engine,text
@pytest.mark.skipif(not os.getenv("RC_POSTGRES_URL"),reason="Dedicated migrated PostgreSQL URL required")
def test_postgres_rls():
    with create_engine(os.environ["RC_POSTGRES_URL"]).begin() as c:
        assert not c.execute(text("SELECT rolsuper OR rolbypassrls FROM pg_roles WHERE rolname=current_user")).scalar()
        assert c.execute(text("SELECT relrowsecurity AND relforcerowsecurity FROM pg_class WHERE oid='patient_v2'::regclass")).scalar()
        c.execute(text("SELECT set_config('app.tenant','rc-nonexistent',true)"))
        assert c.execute(text("SELECT count(*) FROM patient_v2")).scalar()==0
