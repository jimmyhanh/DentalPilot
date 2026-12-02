from alembic import op
from sqlalchemy import inspect, text
from main import Base
from cloud_security import encrypt_secret
revision="0009"
down_revision=None
branch_labels=None
depends_on=None
def upgrade():
    c=op.get_bind()
    Base.metadata.create_all(c)
    if c.dialect.name=="postgresql":
        op.execute("ALTER TABLE mfa_v8 ALTER COLUMN secret TYPE VARCHAR(255)")
    for row in c.execute(text("SELECT user_id,secret FROM mfa_v8")).all():
        if not row.secret.startswith("enc:"):
            c.execute(text("UPDATE mfa_v8 SET secret=:secret WHERE user_id=:id"),{"secret":encrypt_secret(row.secret),"id":row.user_id})
def downgrade():
    raise RuntimeError("Restore verified pre-upgrade backup instead")
