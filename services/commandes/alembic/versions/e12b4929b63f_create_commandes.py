from alembic import op
import sqlalchemy as sa

revision = "e12b4929b63f"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "commandes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("produit_id", sa.Integer(), nullable=False),
        sa.Column("quantite", sa.Integer(), nullable=False),
        sa.Column("prix_unitaire", sa.Float(), nullable=False),
        sa.Column("statut", sa.String(), nullable=False),
    )


def downgrade():
    op.drop_table("commandes")
