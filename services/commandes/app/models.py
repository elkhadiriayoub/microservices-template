
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Commande(Base):
    __tablename__ = "commandes"

    id: Mapped[int] = mapped_column(primary_key=True)
    produit_id: Mapped[int]
    quantite: Mapped[int]
    prix_unitaire: Mapped[float]
    statut: Mapped[str] = mapped_column(default="CREEE")
    email: Mapped[str] = mapped_column(server_default="client@demo.shop")