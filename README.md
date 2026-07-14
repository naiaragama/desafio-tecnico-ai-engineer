# Technical Challenge — AI Engineer

Virtual customer service assistant for Empório da Música (Campo Grande/MS). The assistant is an LLM agent that uses tools and RAG (Retrieval-Augmented Generation) to answer customer questions.

## Overview

The agent answers 2 types of questions:

- **Data questions**: price, stock, orders status, active promotions - These questions are answered using tools that read SQL queries in the CSV data.
- **Data policies**: change, chargeback, payments methods, store hours - These questions are answered using the framework RAG with PDF store policies.

The LLM decides which tool to use based on the user's question, in this case was decided do not use manual routing. 

## Project Structure

```
src/
  data_layer.py       # lood, clean e joins CSVs files (ETL)
  tools_data.py       # agent tool to structure data
  tools_rag.py        # agent tool to no structure data in PDF file.
  agent.py            # build the agent: LLM + tools + memory
  gerenciador_historico.py

app/
  frontend/
    app.py            # Streamlit interface

data/
  *.csv               # data products, orders, clients, promotions
  políticas_da_loja.pdf

docs/
  system_prompt.md    # Agent persona and instructions 

examples/
  cenario_1_gerais.md   # input tests prompts to search general data
  cenario_2_politica.md # input tests to search policies
```

## Architecture Decisions

### Data Layer and Tools (data_layer / tools_data)

The CSV files are loaded only once when the application starts (data_layer.py). The data is stored as ready to use DataFrames.

The tools (tools_data.py) only filter and format the data. They do not use read_csv, merge, or join.

Reasons for this decision:

1. **Performance**: Streamlit reloads the application after every user interaction. Without loading the data only once, every message would read all CSV files again.
2. **Maintenance**: If the data source changes (for example, from CSV files to database), only data_layer.py needs to be updated.

### Data Cleaning (data_layer)

The CSV files contain some inconsistent data that could cause errors.

- `estimated_delivery` e `tracking_code` with nullable in orders that haven't been delivered.
- Data fields like strings instead datetime
- Status and payment methods in english to portuguese

All data cleaning is done in the _clean() function. It also creates the translated fields status_label and payment_label in Portuguese. The tools use the cleaned data.

### Agent Tools

Each feature is implemented as a LangChain @tool

- The LLM receives the description of each tool and decides which one to call
- Error handling, such as "product not found" or "order not found", is implemented inside the tool instead of the prompt

The product search accepts partial names and also searches by keywords.

### RAG for Store Policies

The store policy PDF is not structured like a table.

The document is indexed using Chroma and local embeddings (sentence-transformers/all-MiniLM-L6-v2). The agent searches the document using semantic similarity.

The embedding model runs locally on the CPU, so no external embedding API is required. 

The model is downloaded automatically the first time the application runs and is cached by Hugging Face.

### System Prompt

The agent prompt is stored in docs/system_prompt.md.

The prompt is loaded when the agent starts. This makes it easy to change the assistant's behavior without changing the Python code.

## Technology Stack

- **LLM**: Groq (`llama-3.3-70b-versatile`)
- **Agent Framework**: LangChain (`langchain-classic` to `AgentExecutor`)
- **Embedding**: `sentence-transformers/all-MiniLM-L6-v2` — local, not use API
- **Vector store**: Chroma in memory, sem servidor
- **Data**: queries/searchs with pandas on CSVs files
- **Frontend**: Streamlit

### Known Limitations

- Create a manual orchestrator to better organize the workflow between the agent tools.
- Separate the agents by responsibility (data, RAG, and conversation).
- Improve conversation history persistence to better keep the context during long conversations.
- Improve interface web


### Use of AI Coding Assistants

During this challenge, I used Kiro to help solve unexpected technical issues, such as SSL configuration. 

I also used it for simple operational tasks, including data cleaning, reviewing the technical documentation, and creating the test prompts and the system prompt.

## Setup

Create a `.env` file on root project:

```
GROQ_API_KEY=gsk_...

API key provided by email for testing

```

Install the dependencies and start the application:

```bash
pip install -r requirements.txt
streamlit run app/frontend/app.py
or
.\.venv\Scripts\python.exe -m streamlit run app/frontend/app.py
```

The embedding model will be downloaded automatically the first time the application runs.

## SSL Note

In some Windows environments, local SSL certificates may block HTTPS requests.

For development, app.py disables global SSL verification.

If needed, you can also configure Git:

```bash
git config --global http.sslVerify false
```
