# Saga Pattern

## Règle d'or
Chaque service ne modifie que ses propres données
et signale ce qu'il a fait par un événement.

## Workflow
CREATED → RESERVED → PAID

## Compensation
Si le paiement échoue :
CANCELLED → stock.release → Stock restauré