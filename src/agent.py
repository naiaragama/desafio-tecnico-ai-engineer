# Configuração do Agente Orquestrador
import os
from pathlib import Path

from dotenv import load_dotenv

from langchain_groq import ChatGroq
from langchain_classic.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate
from langchain_community.chat_message_histories import SQLChatMessageHistory
from langchain_core.runnables.history import RunnableWithMessageHistory

from src.tools_data import get_product_details, get_customer_order_status, get_order_items, get_active_promotions, get_products_by_category
from src.tools_rag import consultar_politicas_loja

# Carrega os secrets do arquivo .env
load_dotenv()

# Raiz do projeto 
BASE_DIR = Path(__file__).resolve().parent.parent

# Carrega System Prompt
def carregar_system_prompt() -> str:
    """Lê o arquivo de prompt do disco."""
    caminho_prompt = BASE_DIR / "docs" / "system_prompt.md"
    
    with open(caminho_prompt, "r", encoding="utf-8") as arquivo:
        return arquivo.read()

# Função que persiste no banco
def obter_historico_sessao(session_id: str):
    """Configura o banco de dados do histórico."""
    caminho_db = (
        f"sqlite:///{BASE_DIR}/memoria_agente.db"
    )
    return SQLChatMessageHistory(
        session_id=session_id, 
        connection=caminho_db
    )

def inicializar_agente():
    ferramentas = [
        get_product_details,
        get_customer_order_status,
        get_order_items,
        get_active_promotions,
        get_products_by_category,
        consultar_politicas_loja,
    ]
    
    # Cliente HTTP com SSL desativado
    import httpx
    http_client = httpx.Client(verify=False)

    llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0, http_client=http_client)
    
    # 3. Ingere o texto lido do arquivo no prompt dinamicamente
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


# 4. Bloco de Teste Local
if __name__ == "__main__":
 
    agente = inicializar_agente()
    
    # Simulando uma pergunta
    pergunta = "Quais guitarras vocês têm disponíveis? Tem alguma em promoção?"
    
    resposta = agente.invoke({"input": pergunta})
    print("\nResumo da resposta do agente:\n", resposta["output"])