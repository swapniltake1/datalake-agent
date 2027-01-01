import os
from dotenv import load_dotenv
from azure.identity import ClientSecretCredential
from azure.storage.filedatalake import DataLakeServiceClient  # pyright: ignore[reportMissingImports]

load_dotenv()

credential = ClientSecretCredential(
    tenant_id=os.getenv("AZURE_TENANT_ID"),
    client_id=os.getenv("AZURE_CLIENT_ID"),
    client_secret=os.getenv("AZURE_CLIENT_SECRET")
)

service_client = DataLakeServiceClient(
    account_url=(
        f"https://{os.getenv('AZURE_STORAGE_ACCOUNT_NAME')}"
        ".dfs.core.windows.net"
    ),
    credential=credential
)

filesystem_client = service_client.get_file_system_client(
    os.getenv("AZURE_FILESYSTEM_NAME")
)

print("ADLS connection successful!")

for path in filesystem_client.get_paths():
    print(path.name)