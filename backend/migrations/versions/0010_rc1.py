from alembic import op
from release import BillingLink, BillingEvent
revision="0010"
down_revision="0009"
branch_labels=None
depends_on=None
def upgrade():
    for table in (BillingLink.__table__,BillingEvent.__table__):table.create(op.get_bind(),checkfirst=True)
def downgrade():
    raise RuntimeError("Restore verified backup")
