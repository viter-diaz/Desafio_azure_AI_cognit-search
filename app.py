import os
from typing import Any

from azure.core.credentials import AzureKeyCredential
from azure.core.exceptions import HttpResponseError
from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import (
    SearchableField,
    SearchFieldDataType,
    SearchIndex,
    SimpleField,
)
from dotenv import load_dotenv


load_dotenv()

ENDPOINT = os.getenv("AZURE_SEARCH_ENDPOINT")
ADMIN_KEY = os.getenv("AZURE_SEARCH_ADMIN_KEY")
INDEX_NAME = os.getenv("AZURE_SEARCH_INDEX_NAME", "documentos-industriais")


def validar_configuracao() -> None:
    if not ENDPOINT:
        raise ValueError("AZURE_SEARCH_ENDPOINT não foi configurado no arquivo .env.")

    if not ADMIN_KEY:
        raise ValueError("AZURE_SEARCH_ADMIN_KEY não foi configurado no arquivo .env.")


def criar_indice() -> None:
    credential = AzureKeyCredential(ADMIN_KEY)

    index_client = SearchIndexClient(
        endpoint=ENDPOINT,
        credential=credential,
    )

    campos = [
        SimpleField(
            name="id",
            type=SearchFieldDataType.String,
            key=True,
            filterable=True,
        ),
        SearchableField(
            name="titulo",
            type=SearchFieldDataType.String,
            searchable=True,
            sortable=True,
        ),
        SearchableField(
            name="conteudo",
            type=SearchFieldDataType.String,
            searchable=True,
        ),
        SimpleField(
            name="categoria",
            type=SearchFieldDataType.String,
            filterable=True,
            facetable=True,
        ),
        SimpleField(
            name="linha",
            type=SearchFieldDataType.String,
            filterable=True,
            facetable=True,
        ),
    ]

    indice = SearchIndex(
        name=INDEX_NAME,
        fields=campos,
    )

    index_client.create_or_update_index(indice)

    print(f'Índice "{INDEX_NAME}" criado ou atualizado com sucesso.')


def carregar_documentos() -> None:
    credential = AzureKeyCredential(ADMIN_KEY)

    search_client = SearchClient(
        endpoint=ENDPOINT,
        index_name=INDEX_NAME,
        credential=credential,
    )

    documentos: list[dict[str, Any]] = [
        {
            "id": "1",
            "titulo": "Falha de comunicação do PLC",
            "conteudo": (
                "Falha de comunicação entre o PLC Siemens S7-300 "
                "e o sistema supervisório. Verificar rede industrial, "
                "endereçamento IP e estado da CPU."
            ),
            "categoria": "Automação",
            "linha": "TRIM",
        },
        {
            "id": "2",
            "titulo": "Alarme do inversor",
            "conteudo": (
                "O inversor apresentou sobrecorrente durante a partida "
                "do motor. Verificar carga mecânica, cabeamento e parâmetros."
            ),
            "categoria": "Elétrica",
            "linha": "FINAL",
        },
        {
            "id": "3",
            "titulo": "Sensor sem sinal",
            "conteudo": (
                "Sensor indutivo não detecta a peça. Verificar alimentação "
                "24 V, alinhamento, distância e entrada digital do PLC."
            ),
            "categoria": "Instrumentação",
            "linha": "CHASSIS",
        },
        {
            "id": "4",
            "titulo": "Parada do transportador",
            "conteudo": (
                "Transportador parado por atuação do relé térmico. "
                "Verificar motor, corrente, bloqueio mecânico e contator."
            ),
            "categoria": "Manutenção",
            "linha": "GOMA",
        },
        {
            "id": "5",
            "titulo": "Erro de comunicação Profibus",
            "conteudo": (
                "Falha de comunicação Profibus com servo Festo. "
                "Verificar conectores, terminação, endereço do equipamento "
                "e diagnóstico da rede."
            ),
            "categoria": "Automação",
            "linha": "TRP",
        },
    ]

    resultado = search_client.upload_documents(documents=documentos)

    enviados = sum(1 for item in resultado if item.succeeded)

    print(f"{enviados} documentos enviados para o Azure AI Search.")


def pesquisar(texto: str) -> None:
    credential = AzureKeyCredential(ADMIN_KEY)

    search_client = SearchClient(
        endpoint=ENDPOINT,
        index_name=INDEX_NAME,
        credential=credential,
    )

    resultados = search_client.search(
        search_text=texto,
        select=["id", "titulo", "conteudo", "categoria", "linha"],
        top=10,
    )

    encontrou = False

    print("\nResultados encontrados:\n")

    for documento in resultados:
        encontrou = True

        print("-" * 60)
        print(f"Pontuação: {documento.get('@search.score')}")
        print(f"Título: {documento.get('titulo')}")
        print(f"Categoria: {documento.get('categoria')}")
        print(f"Linha: {documento.get('linha')}")
        print(f"Conteúdo: {documento.get('conteudo')}")

    if not encontrou:
        print("Nenhum documento encontrado.")


def menu() -> None:
    while True:
        print("\n=== Azure AI Search ===")
        print("1 - Criar ou atualizar índice")
        print("2 - Enviar documentos")
        print("3 - Pesquisar")
        print("0 - Sair")

        opcao = input("Escolha uma opção: ").strip()

        try:
            if opcao == "1":
                criar_indice()

            elif opcao == "2":
                carregar_documentos()

            elif opcao == "3":
                texto = input("Digite o termo da pesquisa: ").strip()

                if not texto:
                    print("Digite algum termo para pesquisar.")
                    continue

                pesquisar(texto)

            elif opcao == "0":
                print("Programa finalizado.")
                break

            else:
                print("Opção inválida.")

        except HttpResponseError as erro:
            print("\nErro retornado pelo Azure AI Search:")
            print(erro.message)

        except Exception as erro:
            print(f"\nErro: {erro}")


if __name__ == "__main__":
    validar_configuracao()
    menu()
    