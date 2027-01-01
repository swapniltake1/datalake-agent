
from abc import ABC, abstractmethod
from typing import Any


class DataLakeUtils(ABC):

    @abstractmethod
    def upload_file(
        self,
        local_path: str,
        destination_path: str,
        overwrite: bool = False
    ) -> None:
        """Upload a local file to the data lake."""
        pass

    @abstractmethod
    def download_file(
        self,
        source_path: str,
        local_path: str
    ) -> None:
        """Download a file from the data lake."""
        pass

    @abstractmethod
    def list_files(
        self,
        directory_path: str = "",
        recursive: bool = False
    ) -> list[str]:
        """List files in a directory."""
        pass

    @abstractmethod
    def delete_file(self, file_path: str) -> None:
        """Delete a file from the data lake."""
        pass

    @abstractmethod
    def create_directory(self, directory_path: str) -> None:
        """Create a directory in the data lake."""
        pass

    @abstractmethod
    def delete_directory(
        self,
        directory_path: str,
        recursive: bool = False
    ) -> None:
        """Delete a directory from the data lake."""
        pass

    @abstractmethod
    def file_exists(self, file_path: str) -> bool:
        """Check whether a file exists."""
        pass

    @abstractmethod
    def directory_exists(self, directory_path: str) -> bool:
        """Check whether a directory exists."""
        pass

    @abstractmethod
    def get_file_metadata(
        self,
        file_path: str
    ) -> dict[str, Any]:
        """Retrieve file metadata."""
        pass

    @abstractmethod
    def copy_file(
        self,
        source_path: str,
        destination_path: str,
        overwrite: bool = False
    ) -> None:
        """Copy a file within the data lake."""
        pass

    @abstractmethod
    def move_file(
        self,
        source_path: str,
        destination_path: str,
        overwrite: bool = False
    ) -> None:
        """Move or rename a file within the data lake."""
        pass

    @abstractmethod
    def read_file(
        self,
        file_path: str,
        encoding: str = "utf-8"
    ) -> str:
        """Read the contents of a file."""
        pass

    @abstractmethod
    def write_file(
        self,
        file_path: str,
        content: str,
        encoding: str = "utf-8",
        overwrite: bool = False
    ) -> None:
        """Write content to a file."""
        pass

    @abstractmethod
    def append_to_file(
        self,
        file_path: str,
        content: str,
        encoding: str = "utf-8"
    ) -> None:
        """Append content to a file."""
        pass

    @abstractmethod
    def get_directory_metadata(
        self,
        directory_path: str
    ) -> dict[str, Any]:
        """Retrieve directory metadata."""
        pass

    @abstractmethod
    def move_directory(
        self,
        source_path: str,
        destination_path: str,
        overwrite: bool = False
    ) -> None:
        """Move or rename a directory within the data lake."""
        pass

    @abstractmethod
    def copy_directory(
        self,
        source_path: str,
        destination_path: str,
        overwrite: bool = False
    ) -> None:
        """Copy a directory within the data lake."""
        pass

    @abstractmethod
    def get_file_size(self, file_path: str) -> int:
        """Get the size of a file in bytes."""
        pass

    @abstractmethod
    def get_directory_size(self, directory_path: str) -> int:
        """Get the total size of a directory in bytes."""
        pass

    @abstractmethod
    def get_file_checksum(self, file_path: str, algorithm: str = "md5") -> str:
        """Get the checksum of a file using the specified algorithm."""
        pass    

    @abstractmethod
    def get_directory_checksum(self, directory_path: str, algorithm: str = "md5") -> str:
        """Get the checksum of a directory using the specified algorithm."""
        pass

    