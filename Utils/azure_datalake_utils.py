import os
from typing import Any
from azure.identity import ClientSecretCredential
from azure.storage.filedatalake import DataLakeServiceClient

from .datalake_utils import DataLakeUtils


class AzureDataLakeUtils(DataLakeUtils):

    def __init__(
        self,
        account_name: str,
        filesystem_name: str,
        tenant_id: str,
        client_id: str,
        client_secret: str,
    ):
        self.account_name = account_name
        self.filesystem_name = filesystem_name

        # Authenticate using Microsoft Entra ID
        self.credential = ClientSecretCredential(
            tenant_id=tenant_id,
            client_id=client_id,
            client_secret=client_secret,
        )

        # Initialize ADLS Gen2 service client
        account_url = f"https://{account_name}.dfs.core.windows.net"

        self.service_client = DataLakeServiceClient(
            account_url=account_url,
            credential=self.credential,
        )

        # Initialize filesystem client
        self.filesystem_client = (
            self.service_client.get_file_system_client(
                filesystem_name
            )
        )

    def upload_file(
        self,
        local_path: str,
        destination_path: str,
        overwrite: bool = False,
    ) -> None:
        if not os.path.isfile(local_path):
            raise FileNotFoundError(local_path)

        file_client = self.filesystem_client.get_file_client(
            destination_path
        )

        with open(local_path, "rb") as file:
            file_client.upload_data(
                file,
                overwrite=overwrite,
            )

    def download_file(
        self,
        source_path: str,
        local_path: str,
    ) -> None:
        file_client = self.filesystem_client.get_file_client(
            source_path
        )

        os.makedirs(
            os.path.dirname(os.path.abspath(local_path)),
            exist_ok=True,
        )

        with open(local_path, "wb") as file:
            download = file_client.download_file()
            download.readinto(file)

    def list_files(
        self,
        directory_path: str = "",
        recursive: bool = False,
    ) -> list[str]:
        paths = self.filesystem_client.get_paths(
            path=directory_path or None,
            recursive=recursive,
        )

        return [path.name for path in paths]

    def delete_file(self, file_path: str) -> None:
        file_client = self.filesystem_client.get_file_client(
            file_path
        )
        file_client.delete_file()

    def create_directory(self, directory_path: str) -> None:
        directory_client = self.filesystem_client.get_directory_client(
            directory_path
        )
        directory_client.create_directory()

    def delete_directory(
        self,
        directory_path: str,
        recursive: bool = False,
    ) -> None:
        directory_client = self.filesystem_client.get_directory_client(
            directory_path
        )

        directory_client.delete_directory()

    def file_exists(self, file_path: str) -> bool:
        file_client = self.filesystem_client.get_file_client(
            file_path
        )
        return file_client.exists()

    def directory_exists(self, directory_path: str) -> bool:
        directory_client = self.filesystem_client.get_directory_client(
            directory_path
        )
        return directory_client.exists()

    def get_file_metadata(
        self,
        file_path: str,
    ) -> dict[str, Any]:
        file_client = self.filesystem_client.get_file_client(
            file_path
        )

        properties = file_client.get_file_properties()

        return {
            "name": file_path,
            "size": properties.size,
            "content_type": properties.content_settings.content_type,
            "last_modified": properties.last_modified.isoformat()
            if properties.last_modified else None,
            "etag": properties.etag,
        }

    def copy_file(
        self,
        source_path: str,
        destination_path: str,
        overwrite: bool = False,
    ) -> None:
        source_client = self.filesystem_client.get_file_client(
            source_path
        )

        destination_client = self.filesystem_client.get_file_client(
            destination_path
        )

        if not source_client.exists():
            raise FileNotFoundError(source_path)

        if destination_client.exists():
            if not overwrite:
                raise FileExistsError(destination_path)
            destination_client.delete_file()

        source_url = source_client.url

        copy_operation = destination_client.start_copy_from_url(
            source_url
        )

        copy_id = copy_operation["copy_id"]

        properties = destination_client.get_file_properties()

        if properties.copy.id != copy_id or properties.copy.status != "success":
            raise RuntimeError(
                f"ADLS copy did not complete successfully: "
                f"{properties.copy.status}"
            )

    def move_file(
        self,
        source_path: str,
        destination_path: str,
        overwrite: bool = False,
    ) -> None:
        source_client = self.filesystem_client.get_file_client(
            source_path
        )

        if not source_client.exists():
            raise FileNotFoundError(source_path)

        destination_client = self.filesystem_client.get_file_client(
            destination_path
        )

        if destination_client.exists() and not overwrite:
            raise FileExistsError(destination_path)

        source_client.rename_file(
            f"{self.filesystem_name}/{destination_path}"
        )

    def close(self) -> None:
        """Close Azure clients and credentials."""
        self.service_client.close()
        self.credential.close()
