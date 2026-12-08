from bson import ObjectId
from fastapi import HTTPException


def validar_object_id(valor: str) -> ObjectId:
    """Converte str -> ObjectId ou devolve 400 (em vez de estourar um erro 500)."""
    if not ObjectId.is_valid(valor):
        raise HTTPException(status_code=400, detail=f"Identificador inválido: '{valor}'.")
    return ObjectId(valor)


def serializar(valor):
    """Troca ObjectId por str (recursivamente) para o resultado poder virar JSON."""
    if isinstance(valor, ObjectId):
        return str(valor)
    if isinstance(valor, dict):
        return {chave: serializar(item) for chave, item in valor.items()}
    if isinstance(valor, list):
        return [serializar(item) for item in valor]
    return valor
