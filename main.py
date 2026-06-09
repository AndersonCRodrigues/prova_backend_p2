import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Generator

from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import BaseModel, field_validator
from sqlalchemy import Boolean, Column, Float, Integer, String, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/produtos_dev",
)

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


class ProdutoDB(Base):
    __tablename__ = "produtos"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String, nullable=False)
    preco = Column(Float, nullable=False)
    estoque = Column(Integer, default=0, nullable=False)
    ativo = Column(Boolean, default=True, nullable=False)


class ProdutoCreate(BaseModel):
    nome: str
    preco: float
    estoque: int = 0
    ativo: bool = True

    @field_validator("nome")
    @classmethod
    def nome_nao_vazio(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("nome não pode ser vazio")
        return v

    @field_validator("preco")
    @classmethod
    def preco_positivo(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("preco deve ser maior que zero")
        return v

    @field_validator("estoque")
    @classmethod
    def estoque_nao_negativo(cls, v: int) -> int:
        if v < 0:
            raise ValueError("estoque não pode ser negativo")
        return v


class ProdutoResponse(ProdutoCreate):
    id: int

    model_config = {"from_attributes": True}


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="E-commerce Produtos API", version="1.0.0", lifespan=lifespan)


@app.get(
    "/produtos", response_model=list[ProdutoResponse], status_code=status.HTTP_200_OK
)
def listar_produtos(db: Session = Depends(get_db)) -> list[ProdutoDB]:
    return db.query(ProdutoDB).all()


@app.post(
    "/produtos", response_model=ProdutoResponse, status_code=status.HTTP_201_CREATED
)
def criar_produto(payload: ProdutoCreate, db: Session = Depends(get_db)) -> ProdutoDB:
    produto = ProdutoDB(**payload.model_dump())
    db.add(produto)
    db.commit()
    db.refresh(produto)
    return produto


@app.get(
    "/produtos/{produto_id}",
    response_model=ProdutoResponse,
    status_code=status.HTTP_200_OK,
)
def buscar_produto(produto_id: int, db: Session = Depends(get_db)) -> ProdutoDB:
    produto = db.get(ProdutoDB, produto_id)
    if produto is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Produto não encontrado"
        )
    return produto


@app.delete("/produtos/{produto_id}", status_code=status.HTTP_204_NO_CONTENT)
def deletar_produto(produto_id: int, db: Session = Depends(get_db)) -> None:
    produto = db.get(ProdutoDB, produto_id)
    if produto is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Produto não encontrado"
        )
    db.delete(produto)
    db.commit()
