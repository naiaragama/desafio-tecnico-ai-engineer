# Configuração do Agente Orquestrador
import os
from pathlib import Path

from dotenv import load_dotenv

from langchain_groq import ChatGroq
from langchain_classic.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.chat_history import BaseChatMessageHistory
from langchain_core.messages import BaseMessage
from langchain_core.runnables.history import RunnableWithMessageHistory

from src.tools_data import get_product_details, get_customer_order_status, get_order_items, get_active_promotions, get_products_by_category
from src.tools_rag import consultar_politicas_loja

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

# Histórico em memória com limite de janela

MAX_HISTORICO = 6  # últimas 6 mensagens = 3 turnos de conversa

class HistoricoEmMemoria(BaseChatMessageHistory):
    """Histórico em memória com janela deslizante para controlar tamanho do contexto."""

    def __init__(self):
        self._messages: list[BaseMessage] = []

    @property
    def messages(self) -> list[BaseMessage]:
        return self._messages[-MAX_HISTORICO:]

    def add_messages(self, messages: list[BaseMessage]) -> None:
        self._messages.extend(messages)

    def clear(self) -> None:
        self._messages.clear()


# Dicionário de sessões ativas (por session_id)
_sessoes: dict[str, HistoricoEmMemoria] = {}

def obter_historico_sessao(session_id: str) -> BaseChatMessageHistory:
    if session_id not in _sessoes:
        _sessoes[session_id] = HistoricoEmMemoria()
    return _sessoes[session_id]


# ---------------------------------------------------------------------------
# System Prompt
# ---------------------------------------------------------------------------

def carregar_system_prompt() -> str:
    caminho = BASE_DIR / "docs" / "system_prompt.md"
    with open(caminho, "r", encoding="utf-8") as f:
        return f.read()


# ---------------------------------------------------------------------------
# Agente
# ---------------------------------------------------------------------------

def inicializar_agente():
    ferramentas = [
        get_product_details,
        get_customer_order_status,
        get_order_items,
        get_active_promotions,
        get_products_by_category,
        consultar_politicas_loja,
    ]

    import httpx
    http_client = httpx.Client(verify=False)

    llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0, http_client=http_client)

    texto_prompt = carregar_system_prompt()

    prompt = ChatPromptTemplate.from_messages([
        ("system", texto_prompt),
        ("placeholder", "{chat_history}"),
        ("human", "{input}"),
        ("placeholder", "{agent_scratchpad}"),
    ])

    agente = create_tool_calling_agent(llm, ferramentas, prompt)
    agente_executor = AgentExecutor(agent=agente, tools=ferramentas, verbose=True)

    agente_com_memoria = RunnableWithMessageHistory(
        agente_executor,
        obter_historico_sessao,
        input_messages_key="input",
        history_messages_key="chat_history",
    )

    return agente_com_memoria


# ---------------------------------------------------------------------------
# Teste local
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    agente = inicializar_agente()
    pergunta = "Quais guitarras vocês têm disponíveis? Tem alguma em promoção?"
    resposta = agente.invoke({"input": pergunta})
    print("\nResposta:\n", resposta["output"])
