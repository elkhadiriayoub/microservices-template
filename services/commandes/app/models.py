import enum

from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class StatutCommande(str, enum.Enum):
    CREATED = "CREATED"
    RESERVED = "RESERVED"
    PAID = "PAID"
    CANCELLED = "CANCELLED"


class Base(DeclarativeBase):
    pass


class Commande(Base):
    __tablename__ = "commandes"

    id: Mapped[int] = mapped_column(primary_key=True)
    produit_id: Mapped[int]
    quantite: Mapped[int]
    prix_unitaire: Mapped[float]
    statut: Mapped[str] = mapped_column(
        default=StatutCommande.CREATED.value
    )
    email: Mapped[str] = mapped_column(
        server_default="client@demo.shop"
    )
    user_id: Mapped[int] = mapped_column(
        default=0,
        server_default="0"
    )