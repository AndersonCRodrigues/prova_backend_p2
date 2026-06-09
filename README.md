# Produtos API — FastAPI + PostgreSQL + Pytest

API REST de gerenciamento de produtos para e-commerce, com suíte de testes automatizados rodando contra PostgreSQL real em Docker.

---

## Pré-requisitos

- Docker e Docker Compose instalados
- Python 3.12+ (apenas se quiser rodar os testes localmente)

---

## 1. Subir a API em desenvolvimento

```bash
docker-compose up --build
```

Acesse a documentação interativa em: http://localhost:8000/docs

---

## 2. Rodar os testes dentro do container (recomendado)

O serviço `test` usa o profile `test` para não subir junto com a API por padrão.

```bash
# Builda a imagem e roda os testes contra o db_test
docker compose --profile test run --rm test
```

O que acontece internamente:
1. `db_test` sobe e passa no healthcheck
2. O container `test` conecta em `db_test:5432`
3. `pytest` executa, o fixture cria/destrói as tabelas a cada teste
4. O container é removido ao final (`--rm`)

---

## 3. Rodar os testes localmente (alternativa)

```bash
# Sobe apenas o banco de teste
docker compose up -d db_test

# Instala dependências
pip install -r requirements.txt

# Roda os testes
pytest --cov=main --cov-report=term-missing -v
```

---

## 4. Saída esperada do pytest

```
========================= test session starts ==========================
collected 19 items

tests/test_produtos.py::test_listar_produtos_banco_vazio PASSED
tests/test_produtos.py::test_criar_produto_persiste_no_banco PASSED
tests/test_produtos.py::test_criar_produto_aparece_na_listagem PASSED
tests/test_produtos.py::test_buscar_produto_por_id_sucesso PASSED
tests/test_produtos.py::test_buscar_produto_id_inexistente_retorna_404 PASSED
tests/test_produtos.py::test_deletar_produto_retorna_204 PASSED
tests/test_produtos.py::test_deletar_produto_confirma_remocao PASSED
tests/test_produtos.py::test_deletar_produto_inexistente_retorna_404 PASSED
tests/test_produtos.py::test_criar_produto_payload_invalido_retorna_422[nome_vazio] PASSED
tests/test_produtos.py::test_criar_produto_payload_invalido_retorna_422[nome_somente_espacos] PASSED
tests/test_produtos.py::test_criar_produto_payload_invalido_retorna_422[preco_zero] PASSED
tests/test_produtos.py::test_criar_produto_payload_invalido_retorna_422[preco_negativo] PASSED
tests/test_produtos.py::test_criar_produto_payload_invalido_retorna_422[preco_ausente] PASSED
tests/test_produtos.py::test_criar_produto_payload_invalido_retorna_422[nome_ausente] PASSED
tests/test_produtos.py::test_criar_produto_payload_invalido_retorna_422[estoque_negativo] PASSED
tests/test_produtos.py::test_banco_isolado_entre_testes_primeiro PASSED
tests/test_produtos.py::test_banco_isolado_entre_testes_segundo PASSED
tests/test_produtos.py::test_listar_retorna_todos_os_produtos_criados PASSED
tests/test_produtos.py::test_criar_produto_defaults_corretos PASSED

---------- coverage: platform linux, python 3.12.x ----------
Name      Stmts   Miss  Cover
-----------------------------
main.py      52      0   100%
-----------------------------
TOTAL        52      0   100%

========================= 19 passed in X.XXs ===========================
```

---

## 5. Como o isolamento entre testes funciona

Cada teste recebe uma instância fresca do `TestClient` via fixture `client` (escopo `function`).

O ciclo de vida do fixture:

```
Base.metadata.create_all(bind=test_engine)        # cria as tabelas
app.dependency_overrides[get_db] = override_get_db # injeta sessão no db_test
yield TestClient(app)                              # executa o teste
app.dependency_overrides.clear()                   # remove o override
Base.metadata.drop_all(bind=test_engine)           # destrói as tabelas
```

O `drop_all` no teardown garante que nenhum dado persiste entre testes, independente da ordem de execução. O `db_test` não possui volume Docker — os dados somem ao remover o container.