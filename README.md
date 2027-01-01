# Azure Data Lake Agent

An agentic AI project for interacting with a cloud data lake using natural language. The project is being developed with **Azure Data Lake Storage Gen2 (ADLS Gen2)** as its storage layer, **LangChain/LangGraph** for agent workflows, and LLM providers from **Google AI** and **OpenRouter**.

> **Cloud platform:** Microsoft Azure  
> **Storage service:** Azure Data Lake Storage Gen2  
> **Project status:** In development

---

## Overview

The goal of the Data Lake Agent is to provide an intelligent interface for data lake operations and information retrieval. Instead of manually performing every storage or research task, users can submit requests in natural language and have the appropriate agent workflow handle them.

The architecture is organized around a central routing layer and specialized agents:

- **Data Lake Developer Agent** — intended to interpret data-lake requests and perform storage operations such as creating directories, uploading, reading, copying, moving, and deleting files.
- **Web Search Agent** — searches the web for relevant information using Tavily.
- **Insights Analyst Agent** — intended to process supplied information and produce useful insights.
- **Azure Data Lake utility layer** — provides a provider-specific implementation of a common data-lake interface, backed by ADLS Gen2.

The repository currently contains the Azure storage utility implementation, the web-search agent, shared LLM configuration, and supporting schemas/utilities. The central router, Data Lake Developer Agent, and Insights Analyst Agent are part of the target architecture and are not yet represented as complete runnable components in the repository.

---

## Architecture

The following diagram adapts the supplied architecture to the Azure-based implementation.

```mermaid
flowchart LR
    U[User] --> IN[User Request]
    IN --> ORCH[Agent Orchestrator / Router]

    ORCH --> DLA[Data Lake Developer Agent]
    ORCH --> WEB[Web Search Agent]
    ORCH --> INS[Insights Analyst Agent]

    subgraph AZURE[Microsoft Azure]
        ADLS[(Azure Data Lake Storage Gen2)]
        OPS[Storage Operations]
        DLA <--> OPS
        OPS <--> ADLS
    end

    subgraph STORAGE[ADLS Gen2 Operations]
        CREATE[Create Directory]
        UPLOAD[Upload / Put]
        READ[Read / Download]
        COPY[Copy / Move]
        DELETE[Delete]
        META[Metadata / Size / Checksum]
    end

    OPS --- CREATE
    OPS --- UPLOAD
    OPS --- READ
    OPS --- COPY
    OPS --- DELETE
    OPS --- META

    WEB <--> SEARCH[Tavily Web Search]
    INS --> RESULT[Analyze / Enrich / Generate Insights]
    DLA --> RESULT
    WEB --> RESULT
    RESULT --> OUT[Response to User]

    LLM[Google AI + OpenRouter LLM Fallback] -.-> DLA
    LLM -.-> WEB
    LLM -.-> INS

    classDef implemented fill:#e7f5ec,stroke:#27834a,color:#173d27
    classDef planned fill:#fff4df,stroke:#c58a24,color:#553b0b
    class ADLS,OPS,WEB,SEARCH,LLM implemented
    class ORCH,DLA,INS,RESULT planned
```

**Architecture status:** Green components indicate functionality or integrations present in the repository. Amber components indicate the intended architecture that still needs implementation or integration.

### Request lifecycle

1. A user submits a natural-language request.
2. The target orchestrator routes the request to the appropriate specialist agent.
3. The Data Lake Developer Agent uses the Azure storage utility layer for supported ADLS Gen2 operations.
4. The Web Search Agent can retrieve external information through Tavily.
5. The target Insights Analyst Agent combines relevant information and generates an analytical response.
6. The result is returned to the user.

---

## Technology Stack

| Area | Technology |
|---|---|
| Language | Python 3.12+ |
| Agent framework | LangChain |
| Agent orchestration / graphs | LangGraph |
| Cloud platform | Microsoft Azure |
| Data lake storage | Azure Data Lake Storage Gen2 |
| Azure authentication | Azure Identity — Service Principal |
| Storage SDK | Azure Storage File Data Lake |
| Primary LLM integration | Google AI / Gemini |
| LLM fallback | OpenRouter |
| Web search | Tavily |
| Dependency management | uv |

---

## Repository Structure

```text
data-agent-lake/
├── Agents/
│   └── web_search_agent.py       # LangGraph-based web search agent
├── Utils/
│   ├── __init__.py
│   ├── azure_datalake_utils.py   # ADLS Gen2 implementation
│   ├── datalake_utils.py         # Provider-neutral abstract interface
│   ├── llm_utils.py              # LLM setup and provider fallback
│   ├── logger.py                 # Application logging
│   ├── web_utils.py              # Tavily web-search integration
│   ├── test_adls_conn.py         # ADLS connectivity check
│   └── test_adls_oper.py         # ADLS operation test script
├── models/
│   ├── __init__.py
│   └── agent_schemas.py          # Agent state schemas
├── logs/                         # Runtime logs
├── test_data/                    # Local test files
├── .env.example                  # Environment variable template
├── .gitignore
├── main.py                       # Application entry point (under development)
├── pyproject.toml
├── uv.lock
└── README.md
```

---

## Azure Data Lake Storage Gen2

This project uses **Azure Data Lake Storage Gen2**, not Amazon S3.

ADLS Gen2 combines Azure Blob Storage with a hierarchical namespace, enabling directory-oriented data lake operations. The project connects to the storage account through the Azure Data Lake SDK.

### Azure resources required

Before configuring the project, create or identify:

1. An Azure subscription and resource group.
2. A Storage Account with **Hierarchical namespace** enabled.
3. A Blob container / ADLS Gen2 filesystem.
4. An Azure App Registration / Service Principal for application authentication.

### Required permissions

Assign the Service Principal the **Storage Blob Data Contributor** role at the storage account or filesystem scope.

If you use ADLS Gen2 access-control lists (ACLs), ensure the Service Principal also has the required directory and file permissions, including the necessary execute permissions on parent directories.

---

## Getting Started

### 1. Prerequisites

- Python 3.12 or later
- [uv](https://docs.astral.sh/uv/) package manager
- An Azure Storage Account with hierarchical namespace enabled
- Azure Service Principal credentials
- API keys for the LLM and web-search providers you intend to use

### 2. Clone the repository

```bash
git clone https://github.com/swapniltake1/datalake-agent.git
cd datalake-agent
```

### 3. Install dependencies

```bash
uv sync
```

### 4. Configure environment variables

Copy the example environment file.

**Windows PowerShell:**

```powershell
Copy-Item .env.example .env
```

**macOS / Linux:**

```bash
cp .env.example .env
```

Open `.env` and provide your credentials:

```env
# LLM providers
GEMINI_API_KEY=your_gemini_api_key
OPENROUTER_API_KEY=your_openrouter_api_key

# Web search
TAVILY_API_KEY=your_tavily_api_key

# Azure Service Principal
AZURE_TENANT_ID=your_azure_tenant_id
AZURE_CLIENT_ID=your_azure_client_id
AZURE_CLIENT_SECRET=your_azure_client_secret

# Azure Data Lake Storage Gen2
AZURE_STORAGE_ACCOUNT_NAME=your_storage_account_name
AZURE_FILESYSTEM_NAME=your_filesystem_name
```

Keep the real `.env` file private. Never commit credentials, API keys, or client secrets to GitHub.

### 5. Verify Azure Data Lake connectivity

Run the connection test:

```powershell
uv run python Utils/test_adls_conn.py
```

### 6. Test ADLS Gen2 operations

Run the storage operations test:

```powershell
uv run python Utils/test_adls_oper.py
```

The test script checks filesystem access and exercises operations such as directory creation, file upload, listing, existence checks, metadata retrieval, download, copy, move, and deletion.

### 7. Run the Web Search Agent

After configuring the required Google AI, OpenRouter, and Tavily API keys:

```powershell
uv run python -m Agents.web_search_agent
```

The current Web Search Agent includes a LangGraph workflow that invokes an LLM, executes the search tool when requested, and loops back to the LLM to produce a response.

> The repository's `main.py` and the complete multi-agent router workflow are still under development. The commands above run the currently available component-level checks and agent.

---

## Azure Data Lake Utility Layer

The storage abstraction is split into two layers:

- `Utils/datalake_utils.py` defines the provider-neutral `DataLakeUtils` abstract interface.
- `Utils/azure_datalake_utils.py` implements that interface using Azure Data Lake Storage Gen2.

This separation keeps storage-specific SDK details out of the shared interface and provides a foundation for integrating storage operations into agent tools.

### Implemented storage operations

The Azure implementation provides methods for:

| Operation | Method |
|---|---|
| Upload a local file | `upload_file()` |
| Download a file | `download_file()` |
| List files and paths | `list_files()` |
| Delete a file | `delete_file()` |
| Create a directory | `create_directory()` |
| Delete a directory | `delete_directory()` |
| Check file existence | `file_exists()` |
| Check directory existence | `directory_exists()` |
| Retrieve file metadata | `get_file_metadata()` |
| Copy a file | `copy_file()` |
| Move a file | `move_file()` |
| Read file content | `read_file()` |
| Write file content | `write_file()` |
| Append to a file | `append_to_file()` |
| Retrieve directory metadata | `get_directory_metadata()` |
| Move a directory | `move_directory()` |
| Copy a directory | `copy_directory()` |
| Get file size | `get_file_size()` |
| Get directory size | `get_directory_size()` |
| Calculate file checksum | `get_file_checksum()` |
| Calculate directory checksum | `get_directory_checksum()` |

### Authentication approach

The current implementation authenticates with an Azure Service Principal using:

- Tenant ID
- Client ID
- Client Secret

The Azure SDK creates a `ClientSecretCredential` and uses it to initialize the `DataLakeServiceClient`.

---

## LLM Provider Strategy

The shared LLM configuration in `Utils/llm_utils.py` supports a model fallback chain.

- Google AI models are attempted first.
- OpenRouter models are configured as fallback options.
- Tool binding is supported through `pick_agentic_llm(tools=...)`, allowing tools to be made available to the selected agent model.

This design helps the agent workflow continue across supported providers when a model request fails, subject to provider availability, API limits, and valid credentials.

---

## Logging

Application logging is configured in `Utils/logger.py`.

- Logs are written to the console.
- File logging is enabled by default.
- Log files are stored in the `logs/` directory.
- Log rotation is configured with a 5 MB file limit and up to three backup files.

Do not write secrets, access tokens, or sensitive data to application logs.

---

## Security Considerations

- Keep `.env` out of version control.
- Use a dedicated Service Principal for application access.
- Follow least-privilege access and grant only the Azure roles and ACLs required.
- Prefer a managed identity over a client secret when deploying to an Azure service that supports it.
- Rotate credentials periodically and store production secrets in Azure Key Vault or an equivalent secret manager.
- Avoid logging credentials, tokens, or sensitive file contents.

---

## Development Roadmap

The following items represent the intended evolution of the architecture; they should not be interpreted as already completed.

- [x] Define a provider-neutral data lake interface.
- [x] Implement the Azure Data Lake Storage Gen2 utility layer.
- [x] Configure Azure Service Principal authentication.
- [x] Add ADLS connectivity and operation test scripts.
- [x] Implement the LangGraph-based Web Search Agent.
- [x] Add Google AI and OpenRouter LLM fallback configuration.
- [ ] Implement the Data Lake Developer Agent and expose storage methods as agent tools.
- [ ] Implement the central request router / multi-agent orchestrator.
- [ ] Implement the Insights Analyst Agent.
- [ ] Connect agent outputs and storage context into an end-to-end workflow.
- [ ] Add automated unit and integration tests.
- [ ] Add a user-facing application or API entry point.

---

## Contributing

Contributions, bug reports, and suggestions are welcome.

1. Fork the repository.
2. Create a feature branch.
3. Make focused changes and add or update tests.
4. Verify the relevant checks locally.
5. Open a pull request with a clear description of the change.

---

## License

No license has been specified in the repository yet. Unless and until a license is added, the project should be treated as having all rights reserved.

---

## Acknowledgements

This project is inspired by the agentic data lake architecture demonstrated in the original AWS-oriented implementation, with the storage integration adapted for Microsoft Azure Data Lake Storage Gen2.
