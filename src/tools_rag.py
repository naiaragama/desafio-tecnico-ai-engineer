import os
from pathlib import Path
from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_core.tools import tool

BASE_DIR = Path(__file__).resolve().parent.parent

# Carregado uma única vez na inicialização do app
_retriever = None

def inicializar_vector_db():
    """Lê o PDF, cria chunks e monta o banco vetorial com embedding em nuvem (Google)."""
    global _retriever
    if _retriever is not None:
        return _retriever

    caminho_pdf = str(BASE_DIR / "data" / "políticas_da_loja.pdf")

    # 1. Extração do texto
    loader = PyPDFLoader(caminho_pdf)
    docs = loader.load()

    # 2. Divisão em chunks menores
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50,
    )
    chunks = splitter.split_documents(docs)

    # 3. Embedding (Usando a API do Google que já está liberada na sua rede)
    chave_google = os.getenv("GOOGLE_API_KEY")
    embedding = GoogleGenerativeAIEmbeddings(
        model="models/embedding-001",
        google_api_key=chave_google
    )

    # 4. Criação do vector store em memória
    vector_store = Chroma.from_documents(
        documents=chunks,
        embedding=embedding,
    )

    # Retorna 4 fragmentos para garantir bastante contexto em português
    _retriever = vector_store.as_retriever(search_kwargs={"k": 4})
    return _retriever


@tool
def consultar_politicas_loja(duvida: str) -> str:
    """Consulta as políticas da loja para responder dúvidas sobre trocas,
    devoluções, horários, formas de pagamento, frete e regras gerais."""
    retriever = inicializar_vector_db()
    documentos = retriever.invoke(duvida)

    if not documentos:
        return "Não encontrei informações relevantes nas políticas da loja."

    return "\n\n".join(doc.page_content for doc in documentos)
