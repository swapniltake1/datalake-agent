import os
import sys
from pathlib import Path

from dotenv import load_dotenv

# Add the project root to sys.path so this file works both as:
#   uv run python -m Utils.test_adls_oper
# and:
#   uv run python Utils/test_adls_oper.py
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from Utils.azure_datalake_utils import AzureDataLakeUtils

load_dotenv(PROJECT_ROOT / ".env")

# Validate configuration before creating Azure SDK clients.
required_env = (
    "AZURE_STORAGE_ACCOUNT_NAME",
    "AZURE_FILESYSTEM_NAME",
    "AZURE_TENANT_ID",
    "AZURE_CLIENT_ID",
    "AZURE_CLIENT_SECRET",
)
missing_env = [name for name in required_env if not os.getenv(name)]
if missing_env:
    raise RuntimeError(
        "Missing required environment variables in .env: "
        + ", ".join(missing_env)
    )

# Initialize Azure Data Lake connection.
adls = AzureDataLakeUtils(
    account_name=os.environ["AZURE_STORAGE_ACCOUNT_NAME"],
    filesystem_name=os.environ["AZURE_FILESYSTEM_NAME"],
    tenant_id=os.environ["AZURE_TENANT_ID"],
    client_id=os.environ["AZURE_CLIENT_ID"],
    client_secret=os.environ["AZURE_CLIENT_SECRET"],
)

LOCAL_DIR = PROJECT_ROOT / "test_data"
LOCAL_DIR.mkdir(exist_ok=True)

source_file = LOCAL_DIR / "sample.txt"
download_file = LOCAL_DIR / "downloaded_sample.txt"

source_file.write_text(
    "Hello Azure Data Lake Storage Gen2!",
    encoding="utf-8",
)

try:
    print("\n1. Checking filesystem access...")
    print("Filesystem:", adls.filesystem_client.get_file_system_properties())

    print("\n2. Creating directory...")
    adls.create_directory("test-folder")
    print("Directory created!")

    print("\n3. Uploading file...")
    adls.upload_file(
        str(source_file),
        "test-folder/sample.txt",
        overwrite=True,
    )
    print("Upload successful!")

    print("\n4. Listing files...")
    files = adls.list_files("test-folder")
    for file in files:
        print(file)

    print("\n5. Checking file exists...")
    print(adls.file_exists("test-folder/sample.txt"))

    print("\n6. Reading file metadata...")
    print(adls.get_file_metadata("test-folder/sample.txt"))

    print("\n7. Downloading file...")
    adls.download_file(
        "test-folder/sample.txt",
        str(download_file),
    )
    print("Downloaded:", download_file.read_text(encoding="utf-8"))

    print("\n8. Copying file...")
    adls.copy_file(
        "test-folder/sample.txt",
        "test-folder/sample-copy.txt",
    )
    print("Copy successful!")

    print("\n9. Moving copied file...")
    adls.move_file(
        "test-folder/sample-copy.txt",
        "test-folder/sample-moved.txt",
    )
    print("Move successful!")

    print("\n10. Deleting test files...")
    adls.delete_file("test-folder/sample.txt")
    adls.delete_file("test-folder/sample-moved.txt")
    print("Files deleted!")

    print("\n11. Deleting test directory...")
    adls.delete_directory("test-folder")
    print("Directory deleted!")

    print("\nALL TESTS COMPLETED!")

finally:
    adls.close()
