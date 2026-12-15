
from pydantic import BaseModel, ConfigDict, Field


class CommandeCreate(BaseModel):
    produit_id: int
    quantite: int = Field(gt=0)


class CommandeRead(BaseModel):
    id: int
    produit_id: int
    quantite: int
    prix_unitaire: float
    statut: str

    model_config = ConfigDict(from_attributes=True)
