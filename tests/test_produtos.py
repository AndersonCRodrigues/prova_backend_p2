import pytest
from fastapi.testclient import TestClient


def test_listar_produtos_banco_vazio(client: TestClient) -> None:
    response = client.get("/produtos")
    assert response.status_code == 200
    assert response.json() == []


def test_criar_produto_persiste_no_banco(client: TestClient) -> None:
    payload = {"nome": "Mouse Gamer", "preco": 199.99, "estoque": 50, "ativo": True}
    create_resp = client.post("/produtos", json=payload)
    assert create_resp.status_code == 201

    data = create_resp.json()
    assert data["id"] is not None
    assert data["nome"] == payload["nome"]
    assert data["preco"] == payload["preco"]

    get_resp = client.get(f"/produtos/{data['id']}")
    assert get_resp.status_code == 200
    assert get_resp.json() == data


def test_criar_produto_aparece_na_listagem(client: TestClient) -> None:
    payload = {"nome": "Monitor 4K", "preco": 1899.00, "estoque": 5, "ativo": True}
    created = client.post("/produtos", json=payload).json()

    lista = client.get("/produtos").json()
    ids = [p["id"] for p in lista]
    assert created["id"] in ids


def test_buscar_produto_por_id_sucesso(
    client: TestClient, produto_existente: dict
) -> None:
    produto_id = produto_existente["id"]
    response = client.get(f"/produtos/{produto_id}")
    assert response.status_code == 200
    assert response.json()["id"] == produto_id


def test_buscar_produto_id_inexistente_retorna_404(client: TestClient) -> None:
    response = client.get("/produtos/999999")
    assert response.status_code == 404
    assert "não encontrado" in response.json()["detail"].lower()


def test_deletar_produto_retorna_204(
    client: TestClient, produto_existente: dict
) -> None:
    produto_id = produto_existente["id"]
    response = client.delete(f"/produtos/{produto_id}")
    assert response.status_code == 204


def test_deletar_produto_confirma_remocao(
    client: TestClient, produto_existente: dict
) -> None:
    produto_id = produto_existente["id"]
    client.delete(f"/produtos/{produto_id}")
    get_resp = client.get(f"/produtos/{produto_id}")
    assert get_resp.status_code == 404


def test_deletar_produto_inexistente_retorna_404(client: TestClient) -> None:
    response = client.delete("/produtos/999999")
    assert response.status_code == 404


PAYLOADS_INVALIDOS = [
    ("nome_vazio", {"nome": "", "preco": 10.0}),
    ("nome_somente_espacos", {"nome": "   ", "preco": 10.0}),
    ("preco_zero", {"nome": "Produto X", "preco": 0}),
    ("preco_negativo", {"nome": "Produto X", "preco": -1.0}),
    ("preco_ausente", {"nome": "Produto X"}),
    ("nome_ausente", {"preco": 10.0}),
    ("estoque_negativo", {"nome": "Produto X", "preco": 10.0, "estoque": -1}),
]


@pytest.mark.parametrize(
    "descricao,payload", PAYLOADS_INVALIDOS, ids=[d for d, _ in PAYLOADS_INVALIDOS]
)
def test_criar_produto_payload_invalido_retorna_422(
    client: TestClient, descricao: str, payload: dict
) -> None:
    response = client.post("/produtos", json=payload)
    assert (
        response.status_code == 422
    ), f"Esperado 422 para '{descricao}', obteve {response.status_code}: {response.text}"


def test_banco_isolado_entre_testes_primeiro(client: TestClient) -> None:
    """Cria um produto; o próximo teste NÃO deve vê-lo."""
    client.post("/produtos", json={"nome": "Produto Isolado A", "preco": 1.0})
    lista = client.get("/produtos").json()
    assert len(lista) == 1


def test_banco_isolado_entre_testes_segundo(client: TestClient) -> None:
    """Banco deve estar vazio — produto criado no teste anterior foi descartado."""
    lista = client.get("/produtos").json()
    assert (
        lista == []
    ), "O banco não foi limpo entre testes. Verifique o teardown do fixture 'client'."


def test_listar_retorna_todos_os_produtos_criados(client: TestClient) -> None:
    nomes = ["Headset", "Webcam", "Hub USB"]
    for nome in nomes:
        client.post("/produtos", json={"nome": nome, "preco": 99.99})

    lista = client.get("/produtos").json()
    assert len(lista) == len(nomes)


def test_criar_produto_defaults_corretos(client: TestClient) -> None:
    payload = {"nome": "Produto Minimal", "preco": 9.99}
    response = client.post("/produtos", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["estoque"] == 0
    assert data["ativo"] is True
