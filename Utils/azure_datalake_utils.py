import hashlib
import os
import time
from typing import Any

from azure.identity import ClientSecretCredential
from azure.storage.filedatalake import DataLakeServiceClient

from .datalake_utils import DataLakeUtils


class AzureDataLakeUtils(DataLakeUtils):
    """Azure Data Lake Storage Gen2 implementation of DataLakeUtils."""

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

        self.credential = ClientSecretCredential(
            tenant_id=tenant_id,
            client_id=client_id,
            client_secret=client_secret,
        )

        account_url = f"https://{account_name}.dfs.core.windows.net"
        self.service_client = DataLakeServiceClient(
            account_url=account_url,
            credential=self.credential,
        )
        self.filesystem_client = self.service_client.get_file_system_client(
            filesystem_name
        )

    def _ensure_parent_directory(self, path: str) -> None:
        """Create missing parent directories for a file path."""
        parent = path.rpartition("/")[0]
        if parent:
            self.filesystem_client.get_directory_client(parent).create_directory()

    def upload_file(
        self,
        local_path: str,
        destination_path: str,
        overwrite: bool = False,
    ) -> None:
        if not os.path.isfile(local_path):
            raise FileNotFoundError(local_path)

        self._ensure_parent_directory(destination_path)
        file_client = self.filesystem_client.get_file_client(destination_path)
        with open(local_path, "rb") as file:
            file_client.upload_data(file, overwrite=overwrite)

    def download_file(self, source_path: str, local_path: str) -> None:
        file_client = self.filesystem_client.get_file_client(source_path)
        os.makedirs(os.path.dirname(os.path.abspath(local_path)), exist_ok=True)
        with open(local_path, "wb") as file:
            file_client.download_file().readinto(file)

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
        self.filesystem_client.get_file_client(file_path).delete_file()

    def create_directory(self, directory_path: str) -> None:
        self.filesystem_client.get_directory_client(
            directory_path
        ).create_directory()

    def delete_directory(
        self,
        directory_path: str,
        recursive: bool = False,
    ) -> None:
        directory_client = self.filesystem_client.get_directory_client(
            directory_path
        )
        if not directory_client.exists():
            raise FileNotFoundError(directory_path)

        # ADLS Gen2 directory deletion removes the directory tree.
        directory_client.delete_directory()

    def file_exists(self, file_path: str) -> bool:
        return self.filesystem_client.get_file_client(file_path).exists()

    def directory_exists(self, directory_path: str) -> bool:
        return self.filesystem_client.get_directory_client(
            directory_path
        ).exists()

    def get_file_metadata(self, file_path: str) -> dict[str, Any]:
        properties = self.filesystem_client.get_file_client(
            file_path
        ).get_file_properties()

        content_settings = properties.content_settings
        return {
            "name": file_path,
            "size": properties.size,
            "content_type": (
                content_settings.content_type if content_settings else None
            ),
            "last_modified": (
                properties.last_modified.isoformat()
                if properties.last_modified else None
            ),
            "etag": properties.etag,
        }

    def copy_file(
        self,
        source_path: str,
        destination_path: str,
        overwrite: bool = False,
    ) -> None:
        source_client = self.filesystem_client.get_file_client(source_path)
        destination_client = self.filesystem_client.get_file_client(
            destination_path
        )

        if not source_client.exists():
            raise FileNotFoundError(source_path)
        if destination_client.exists():
            if not overwrite:
                raise FileExistsError(destination_path)
            destination_client.delete_file()

        self._ensure_parent_directory(destination_path)
        copy_operation = destination_client.start_copy_from_url(source_client.url)
        copy_id = copy_operation.get("copy_id")

        # Server-side copies can be asynchronous. Wait for the final status.
        deadline = time.monotonic() + 120
        while True:
            properties = destination_client.get_file_properties()
            copy_props = properties.copy
            status = copy_props.status if copy_props else None

            if status == "success":
                if copy_id and copy_props.id != copy_id:
                    raise RuntimeError("Azure returned an unexpected copy operation ID.")
                return
            if status in {"failed", "aborted"}:
                description = getattr(copy_props, "status_description", None)
                raise RuntimeError(
                    f"ADLS copy failed for {source_path!r}: "
                    f"{status}. {description or ''}"
                )
            if time.monotonic() >= deadline:
                raise TimeoutError(
                    f"Timed out waiting for ADLS to copy {source_path!r} "
                    f"to {destination_path!r}."
                )
            time.sleep(1)

    def move_file(
        self,
        source_path: str,
        destination_path: str,
        overwrite: bool = False,
    ) -> None:
        source_client = self.filesystem_client.get_file_client(source_path)
        if not source_client.exists():
            raise FileNotFoundError(source_path)

        destination_client = self.filesystem_client.get_file_client(
            destination_path
        )
        if destination_client.exists():
            if not overwrite:
                raise FileExistsError(destination_path)
            destination_client.delete_file()

        self._ensure_parent_directory(destination_path)
        source_client.rename_file(
            f"{self.filesystem_name}/{destination_path}"
        )

    def read_file(self, file_path: str, encoding: str = "utf-8") -> str:
        downloader = self.filesystem_client.get_file_client(
            file_path
        ).download_file()
        return downloader.readall().decode(encoding)

    def write_file(
        self,
        file_path: str,
        content: str,
        encoding: str = "utf-8",
        overwrite: bool = False,
    ) -> None:
        self._ensure_parent_directory(file_path)
        file_client = self.filesystem_client.get_file_client(file_path)
        file_client.upload_data(
            content.encode(encoding),
            overwrite=overwrite,
        )

    def append_to_file(
        self,
        file_path: str,
        content: str,
        encoding: str = "utf-8",
    ) -> None:
        file_client = self.filesystem_client.get_file_client(file_path)
        data = content.encode(encoding)

        if not file_client.exists():
            self._ensure_parent_directory(file_path)
            file_client.create_file()

        current_size = file_client.get_file_properties().size
        if data:
            file_client.append_data(
                data=data,
                offset=current_size,
                length=len(data),
            )
            file_client.flush_data(current_size + len(data))

    def get_directory_metadata(
        self,
        directory_path: str,
    ) -> dict[str, Any]:
        properties = self.filesystem_client.get_directory_client(
            directory_path
        ).get_directory_properties()
        return {
            "name": directory_path,
            "last_modified": (
                properties.last_modified.isoformat()
                if properties.last_modified else None
            ),
            "etag": properties.etag,
            "owner": properties.owner,
            "group": properties.group,
            "permissions": properties.permissions,
        }

    def move_directory(
        self,
        source_path: str,
        destination_path: str,
        overwrite: bool = False,
    ) -> None:
        source_client = self.filesystem_client.get_directory_client(source_path)
        if not source_client.exists():
            raise FileNotFoundError(source_path)

        destination_client = self.filesystem_client.get_directory_client(
            destination_path
        )
        if destination_client.exists():
            if not overwrite:
                raise FileExistsError(destination_path)
            destination_client.delete_directory()

        parent = destination_path.rpartition("/")[0]
        if parent:
            self.filesystem_client.get_directory_client(parent).create_directory()

        source_client.rename_directory(
            f"{self.filesystem_name}/{destination_path}"
        )

    def copy_directory(
        self,
        source_path: str,
        destination_path: str,
        overwrite: bool = False,
    ) -> None:
        source_client = self.filesystem_client.get_directory_client(source_path)
        if not source_client.exists():
            raise FileNotFoundError(source_path)

        destination_client = self.filesystem_client.get_directory_client(
            destination_path
        )
        if destination_client.exists():
            if not overwrite:
                raise FileExistsError(destination_path)
            destination_client.delete_directory()

        destination_client.create_directory()
        source_prefix = source_path.rstrip("/") + "/"

        for item in self.filesystem_client.get_paths(
            path=source_path,
            recursive=True,
        ):
            relative_path = item.name[len(source_prefix):]
            if not relative_path:
                continue

            target_path = f"{destination_path.rstrip('/')}/{relative_path}"
            if item.is_directory:
                self.filesystem_client.get_directory_client(
                    target_path
                ).create_directory()
            else:
                self.copy_file(item.name, target_path, overwrite=False)

    def get_file_size(self, file_path: str) -> int:
        properties = self.filesystem_client.get_file_client(
            file_path
        ).get_file_properties()
        return int(properties.size)

    def get_directory_size(self, directory_path: str) -> int:
        total_size = 0
        for item in self.filesystem_client.get_paths(
            path=directory_path,
            recursive=True,
        ):
            if not item.is_directory:
                total_size += int(item.content_length or 0)
        return total_size

    def get_file_checksum(
        self,
        file_path: str,
        algorithm: str = "md5",
    ) -> str:
        try:
            digest = hashlib.new(algorithm)
        except ValueError as exc:
            raise ValueError(f"Unsupported checksum algorithm: {algorithm}") from exc

        downloader = self.filesystem_client.get_file_client(
            file_path
        ).download_file()
        for chunk in downloader.chunks():
            digest.update(chunk)
        return digest.hexdigest()

    def get_directory_checksum(
        self,
        directory_path: str,
        algorithm: str = "md5",
    ) -> str:
        try:
            digest = hashlib.new(algorithm)
        except ValueError as exc:
            raise ValueError(f"Unsupported checksum algorithm: {algorithm}") from exc

        prefix = directory_path.rstrip("/") + "/"
        paths = sorted(
            item.name
            for item in self.filesystem_client.get_paths(
                path=directory_path,
                recursive=True,
            )
            if not item.is_directory
        )

        # Include each relative path and its content checksum so renames,
        # additions, and deletions change the directory checksum.
        for path in paths:
            relative_path = path[len(prefix):]
            file_checksum = self.get_file_checksum(path, algorithm)
            digest.update(relative_path.encode("utf-8"))
            digest.update(b"\\0")
            digest.update(file_checksum.encode("ascii"))
            digest.update(b"\\n")
        return digest.hexdigest()

    def close(self) -> None:
        """Close Azure clients and credentials."""
        self.service_client.close()
        self.credential.close()
