# RAG sobre o PDF de políticas da loja.
# Embedding local via sentence-transformers

from pathlib import Path
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.tools import tool

BASE_DIR = Path(__file__).resolve().parent.parent

# Carregado uma única vez na inicialização do app
_retriever = None


def inicializar_vector_db():
    """Lê o PDF, cria chunks e monta o banco vetorial com embedding local."""
    global _retriever
    if _retriever is not None:
        return _retriever

    caminho_pdf = str(BASE_DIR / "data" / "políticas_da_loja.pdf")

    # 1. Extração do texto
    loader = PyPDFLoader(caminho_pdf)
    docs = loader.load()

    # 2. Divisão em chunks
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=150,
    )
    chunks = splitter.split_documents(docs)

    # 3. Embedding
    embedding = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )

    # 4. Criação do vector store em memória
    vector_store = Chroma.from_documents(
        documents=chunks,
        embedding=embedding,
    )

    _retriever = vector_store.as_retriever(search_kwargs={"k": 3})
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
