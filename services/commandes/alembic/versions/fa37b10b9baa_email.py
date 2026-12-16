
from alembic import op
import sqlalchemy as sa

revision = "fa37b10b9baa"
down_revision = "e12b4929b63f"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.add_column(
        "commandes",
        sa.Column("email", sa.String(), server_default="client@demo.shop", nullable=False)
    )

def downgrade() -> None:
    op.drop_column("commandes", "email")
