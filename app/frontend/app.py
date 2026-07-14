import os
import ssl
import httpx
import certifi

# Desativa verificação SSL (apenas para desenvolvimento local)
os.environ["SSL_CERT_FILE"] = certifi.where()
os.environ["PYTHONHTTPSVERIFY"] = "0"
os.environ["REQUESTS_CA_BUNDLE"] = ""
os.environ["CURL_CA_BUNDLE"] = ""
os.environ["HUGGINGFACE_HUB_VERBOSITY"] = "warning"
os.environ["HF_HUB_DISABLE_SSL_VERIFICATION"] = "1"

# Monkey-patch no httpx para desativar verificação SSL
_original_client_init = httpx.Client.__init__
_original_async_client_init = httpx.AsyncClient.__init__

def _patched_client_init(self, *args, **kwargs):
    kwargs["verify"] = False
    _original_client_init(self, *args, **kwargs)

def _patched_async_client_init(self, *args, **kwargs):
    kwargs["verify"] = False
    _original_async_client_init(self, *args, **kwargs)

httpx.Client.__init__ = _patched_client_init
httpx.AsyncClient.__init__ = _patched_async_client_init

# Desativa verificação SSL globalmente no contexto padrão do Python
ssl._create_default_https_context = ssl._create_unverified_context

import sys
from pathlib import Path

import streamlit as st

# 1. Configuração de Rota (sys.path)
BASE_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.append(str(BASE_DIR))

# Importando o orquestrador do backend
from src.agent import inicializar_agente

# 2. Configuração Visual da Página
st.set_page_config(
    page_title="Mel - Empório da Música",
    page_icon="🎸",
    layout="centered"
)

st.title("🎸 Empório da Música")

with st.sidebar:
    st.header("⚙️ Controles")
    if st.button("Limpar Histórico de Conversa"):
        # Reseta as mensagens e a memória do agente
        st.session_state.messages = [
            {"role": "assistant", "content": "Olá! Eu sou a Mel. Como posso ajudar hoje?"}
        ]
        # Reinicializa o agente para limpar a memória interna dele
        st.session_state.agent = inicializar_agente()
        st.rerun()
st.caption("Fale com a Mel, nossa assistente virtual!")

# 3. Gerenciamento de Estado (Session State)
if "agent" not in st.session_state:
    st.session_state.agent = inicializar_agente()

if "messages" not in st.session_state:
    # Primeira mensagem da Mel ao abrir a tela
    st.session_state.messages = [
        {
            "role": "assistant", 
            "content": "Olá! Eu sou a Mel. Como posso ajudar hoje?"
        }
    ]

# 4. Renderização do Histórico de Chat
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# 5. Interação com o Usuário
prompt = st.chat_input("Ex: Qual o preço do violão Yamaha?")

if prompt:
    # Mostra a mensagem do usuário imediatamente na tela
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Processa a resposta do Agente e mensagem de carregamento
    with st.chat_message("assistant"):
        with st.spinner("Buscando informações..."):
            # Chama o agente do LangChain
            resposta = st.session_state.agent.invoke(

                {"input": prompt},
                     config={
                    "configurable": {
                    "session_id": "sessao_cliente_001"
                }
            }
        )
            texto_resposta = resposta["output"]
            
            st.markdown(texto_resposta)
        
        # Salva a resposta final no histórico
        st.session_state.messages.append(
            {"role": "assistant", "content": texto_resposta}
        )