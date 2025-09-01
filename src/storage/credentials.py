"""
Encrypted credential storage for MailHelper
"""

import os
import json
import getpass
from pathlib import Path
from typing import Dict, Optional, Any
from dataclasses import dataclass, asdict
from datetime import datetime

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64

from ..core.exceptions import CredentialError, StorageError
from ..core.logging_config import get_logger

logger = get_logger("storage")


@dataclass
class CredentialData:
    """Credential data structure"""

    email: str
    password: str
    domain: Optional[str] = None
    created_at: str = ""
    updated_at: str = ""

    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
        if not self.updated_at:
            self.updated_at = datetime.now().isoformat()


class CredentialManager:
    """Manages encrypted credential storage"""

    def __init__(self, storage_path: Path):
        self.storage_path = storage_path
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self.credentials_file = self.storage_path / "credentials.enc"
        self.key_file = self.storage_path / ".key"
        self._fernet: Optional[Fernet] = None
        self._credentials: Dict[str, CredentialData] = {}

        # Load or create encryption key
        self._ensure_encryption_key()

        # Load existing credentials
        self._load_credentials()

    def _ensure_encryption_key(self) -> None:
        """Ensure encryption key exists"""
        try:
            if self.key_file.exists():
                # Load existing key
                with open(self.key_file, "rb") as f:
                    key = f.read()
            else:
                # Generate new key
                key = Fernet.generate_key()
                with open(self.key_file, "wb") as f:
                    f.write(key)

                # Secure the key file (Windows-specific)
                try:
                    import stat

                    self.key_file.chmod(stat.S_IRUSR | stat.S_IWUSR)
                except:
                    pass

            self._fernet = Fernet(key)

        except Exception as e:
            raise CredentialError(f"Failed to initialize encryption key: {str(e)}")

    def _derive_key_from_password(self, password: str, salt: bytes) -> bytes:
        """Derive encryption key from password"""
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        return base64.urlsafe_b64encode(kdf.derive(password.encode()))

    def _load_credentials(self) -> None:
        """Load encrypted credentials from file"""
        try:
            if not self.credentials_file.exists():
                return

            with open(self.credentials_file, "rb") as f:
                encrypted_data = f.read()

            if not encrypted_data:
                return

            # Decrypt data
            decrypted_data = self._fernet.decrypt(encrypted_data)

            # Parse JSON
            credentials_data = json.loads(decrypted_data.decode())

            # Convert to CredentialData objects
            self._credentials = {}
            for email, cred_data in credentials_data.items():
                self._credentials[email] = CredentialData(**cred_data)

        except Exception as e:
            raise CredentialError(f"Failed to load credentials: {str(e)}")

    def _save_credentials(self) -> None:
        """Save credentials to encrypted file"""
        try:
            # Convert to dict
            credentials_dict = {}
            for email, cred in self._credentials.items():
                credentials_dict[email] = asdict(cred)

            # Convert to JSON
            json_data = json.dumps(credentials_dict, indent=2)

            # Encrypt data
            encrypted_data = self._fernet.encrypt(json_data.encode())

            # Save to file
            with open(self.credentials_file, "wb") as f:
                f.write(encrypted_data)

        except Exception as e:
            raise CredentialError(f"Failed to save credentials: {str(e)}")

    def add_credential(
        self, email: str, password: str, domain: Optional[str] = None
    ) -> None:
        """Add or update credential"""
        try:
            # Update timestamp
            credential = CredentialData(
                email=email,
                password=password,
                domain=domain,
                updated_at=datetime.now().isoformat(),
            )

            self._credentials[email] = credential
            self._save_credentials()

        except Exception as e:
            raise CredentialError(f"Failed to add credential: {str(e)}")

    def get_credential(self, email: str) -> Optional[CredentialData]:
        """Get credential by email"""
        return self._credentials.get(email)

    def get_all_credentials(self) -> Dict[str, CredentialData]:
        """Get all credentials"""
        return self._credentials.copy()

    def remove_credential(self, email: str) -> bool:
        """Remove credential by email"""
        try:
            if email in self._credentials:
                del self._credentials[email]
                self._save_credentials()
                return True
            return False

        except Exception as e:
            raise CredentialError(f"Failed to remove credential: {str(e)}")

    def update_password(self, email: str, new_password: str) -> bool:
        """Update password for existing credential"""
        try:
            if email not in self._credentials:
                return False

            credential = self._credentials[email]
            credential.password = new_password
            credential.updated_at = datetime.now().isoformat()

            self._save_credentials()
            return True

        except Exception as e:
            raise CredentialError(f"Failed to update password: {str(e)}")

    def credential_exists(self, email: str) -> bool:
        """Check if credential exists"""
        return email in self._credentials

    def get_credential_emails(self) -> list:
        """Get list of all credential emails"""
        return list(self._credentials.keys())

    def interactive_login(self) -> CredentialData:
        """Interactive login with credential input"""
        try:
            print("=== MailHelper Login ===")

            # Get email
            email = input("E-Mail-Adresse: ").strip()
            if not email:
                raise CredentialError("E-Mail-Adresse darf nicht leer sein")

            # Check if credential exists
            if self.credential_exists(email):
                print("Anmeldedaten gefunden. Überprüfe Passwort...")

                # Get password
                password = getpass.getpass("Passwort: ")

                # Test credential
                credential = self.get_credential(email)
                if credential.password == password:
                    print("Anmeldung erfolgreich!")
                    return credential
                else:
                    print("Passwort falsch. Bitte erneut eingeben.")
                    return self.interactive_login()
            else:
                print("Neue Anmeldedaten werden erstellt...")

                # Get password
                password = getpass.getpass("Passwort: ")
                password_confirm = getpass.getpass("Passwort bestätigen: ")

                if password != password_confirm:
                    print("Passwörter stimmen nicht überein. Bitte erneut versuchen.")
                    return self.interactive_login()

                # Get domain (optional)
                domain = (
                    input("Domäne (optional, Enter zum Überspringen): ").strip() or None
                )

                # Create credential
                self.add_credential(email, password, domain)
                print("Anmeldedaten erfolgreich gespeichert!")

                return self.get_credential(email)

        except KeyboardInterrupt:
            print("\nLogin abgebrochen")
            raise CredentialError("Login abgebrochen")
        except Exception as e:
            raise CredentialError(f"Login fehlgeschlagen: {str(e)}")

    def validate_credential(self, email: str, password: str) -> bool:
        """Validate credential without loading"""
        try:
            credential = self.get_credential(email)
            return credential is not None and credential.password == password
        except Exception:
            return False

    def clear_all_credentials(self) -> None:
        """Clear all credentials"""
        try:
            self._credentials.clear()
            self._save_credentials()
        except Exception as e:
            raise CredentialError(f"Failed to clear credentials: {str(e)}")

    def get_credential_info(self, email: str) -> Dict[str, Any]:
        """Get credential information (excluding password)"""
        try:
            credential = self.get_credential(email)
            if not credential:
                return {}

            info = asdict(credential)
            # Remove sensitive data
            info.pop("password", None)
            return info

        except Exception as e:
            raise CredentialError(f"Failed to get credential info: {str(e)}")

    def export_credentials(self, export_path: Path) -> None:
        """Export credentials (encrypted) to file"""
        try:
            # Create export data
            export_data = {"exported_at": datetime.now().isoformat(), "credentials": {}}

            for email, credential in self._credentials.items():
                # Remove password from export
                cred_info = asdict(credential)
                cred_info.pop("password", None)
                export_data["credentials"][email] = cred_info

            # Save to file
            with open(export_path, "w", encoding="utf-8") as f:
                json.dump(export_data, f, indent=2, ensure_ascii=False)

        except Exception as e:
            raise CredentialError(f"Failed to export credentials: {str(e)}")

    def import_credentials(self, import_path: Path) -> None:
        """Import credentials from file"""
        try:
            with open(import_path, "r", encoding="utf-8") as f:
                import_data = json.load(f)

            # Validate import data
            if "credentials" not in import_data:
                raise CredentialError("Invalid import file format")

            # Import credentials (without passwords)
            for email, cred_info in import_data["credentials"].items():
                # Create credential without password
                credential = CredentialData(
                    email=email,
                    password="",  # Empty password
                    domain=cred_info.get("domain"),
                    created_at=cred_info.get("created_at", datetime.now().isoformat()),
                    updated_at=cred_info.get("updated_at", datetime.now().isoformat()),
                )

                self._credentials[email] = credential

            self._save_credentials()

        except Exception as e:
            raise CredentialError(f"Failed to import credentials: {str(e)}")
