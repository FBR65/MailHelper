"""
Mail models for Exchange integration
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Dict, Any
from enum import Enum


@dataclass
class ConnectionConfig:
    """Connection configuration"""

    email: str
    password: str
    domain: Optional[str] = None
    autodiscover: bool = True
    access_type: str = "delegate"
    timeout: int = 300
    server_url: Optional[str] = None


class MailStatus(Enum):
    """Mail status enumeration"""

    UNREAD = "unread"
    READ = "read"
    ARCHIVED = "archived"
    DELETED = "deleted"


@dataclass
class EmailAddress:
    """Email address model"""

    email: str
    name: Optional[str] = None
    display_name: Optional[str] = None

    def __str__(self):
        if self.name:
            return f"{self.name} <{self.email}>"
        return self.email


@dataclass
class MailAttachment:
    """Mail attachment model"""

    name: str
    content_type: str
    size: int
    content_id: Optional[str] = None
    attachment_id: Optional[str] = None

    def get_size_mb(self) -> float:
        """Get size in megabytes"""
        return self.size / (1024 * 1024)


@dataclass
class MailItem:
    """Mail item model"""

    item_id: str
    subject: str
    sender: EmailAddress
    recipients: List[EmailAddress]
    datetime_sent: datetime
    datetime_received: datetime
    cc: List[EmailAddress] = field(default_factory=list)
    bcc: List[EmailAddress] = field(default_factory=list)
    body: str = ""
    body_html: Optional[str] = None
    importance: str = "normal"
    sensitivity: str = "normal"
    status: MailStatus = MailStatus.UNREAD
    attachments: List[MailAttachment] = field(default_factory=list)
    folder_path: str = ""
    thread_id: Optional[str] = None
    conversation_id: Optional[str] = None
    categories: List[str] = field(default_factory=list)
    flags: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        # Ensure datetime objects are timezone-aware
        if self.datetime_received.tzinfo is None:
            self.datetime_received = self.datetime_received.replace(
                tzinfo=datetime.now().astimezone().tzinfo
            )
        if self.datetime_sent.tzinfo is None:
            self.datetime_sent = self.datetime_sent.replace(
                tzinfo=datetime.now().astimezone().tzinfo
            )

    def get_recipients_string(self) -> str:
        """Get all recipients as a string"""
        recipients = self.recipients + self.cc + self.bcc
        return ", ".join(str(recipient) for recipient in recipients)

    def has_attachments(self) -> bool:
        """Check if mail has attachments"""
        return len(self.attachments) > 0

    def get_attachment_count(self) -> int:
        """Get number of attachments"""
        return len(self.attachments)

    def get_total_attachment_size(self) -> float:
        """Get total attachment size in MB"""
        return sum(att.get_size_mb() for att in self.attachments)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "item_id": self.item_id,
            "subject": self.subject,
            "sender": str(self.sender),
            "recipients": [str(rec) for rec in self.recipients],
            "cc": [str(cc) for cc in self.cc],
            "bcc": [str(bcc) for bcc in self.bcc],
            "body": self.body,
            "body_html": self.body_html,
            "datetime_received": self.datetime_received.isoformat(),
            "datetime_sent": self.datetime_sent.isoformat(),
            "importance": self.importance,
            "sensitivity": self.sensitivity,
            "status": self.status.value,
            "attachments": [
                {
                    "name": att.name,
                    "content_type": att.content_type,
                    "size": att.size,
                    "content_id": att.content_id,
                    "attachment_id": att.attachment_id,
                }
                for att in self.attachments
            ],
            "folder_path": self.folder_path,
            "thread_id": self.thread_id,
            "conversation_id": self.conversation_id,
            "categories": self.categories,
            "flags": self.flags,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MailItem":
        """Create from dictionary"""
        # Parse datetime objects
        datetime_received = datetime.fromisoformat(data["datetime_received"])
        datetime_sent = datetime.fromisoformat(data["datetime_sent"])

        # Parse email addresses
        sender = (
            EmailAddress(**data["sender"])
            if isinstance(data["sender"], dict)
            else EmailAddress(data["sender"])
        )

        recipients = [
            EmailAddress(**rec) if isinstance(rec, dict) else EmailAddress(rec)
            for rec in data["recipients"]
        ]

        cc = [
            EmailAddress(**cc_rec) if isinstance(cc_rec, dict) else EmailAddress(cc_rec)
            for cc_rec in data.get("cc", [])
        ]

        bcc = [
            EmailAddress(**bcc_rec)
            if isinstance(bcc_rec, dict)
            else EmailAddress(bcc_rec)
            for bcc_rec in data.get("bcc", [])
        ]

        # Parse attachments
        attachments = [MailAttachment(**att) for att in data.get("attachments", [])]

        return cls(
            item_id=data["item_id"],
            subject=data["subject"],
            sender=sender,
            recipients=recipients,
            cc=cc,
            bcc=bcc,
            body=data.get("body", ""),
            body_html=data.get("body_html"),
            datetime_sent=datetime_sent,
            datetime_received=datetime_received,
            importance=data.get("importance", "normal"),
            sensitivity=data.get("sensitivity", "normal"),
            status=MailStatus(data.get("status", "unread")),
            attachments=attachments,
            folder_path=data.get("folder_path", ""),
            thread_id=data.get("thread_id"),
            conversation_id=data.get("conversation_id"),
            categories=data.get("categories", []),
            flags=data.get("flags", {}),
        )


@dataclass
class MailFolder:
    """Mail folder model"""

    folder_id: str
    name: str
    display_name: str
    total_count: int
    unread_count: int
    folder_path: str
    parent_folder_id: Optional[str] = None
    child_folder_count: int = 0
    is_search_folder: bool = False

    def get_unread_percentage(self) -> float:
        """Get percentage of unread mails"""
        if self.total_count == 0:
            return 0.0
        return (self.unread_count / self.total_count) * 100

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "folder_id": self.folder_id,
            "name": self.name,
            "display_name": self.display_name,
            "total_count": self.total_count,
            "unread_count": self.unread_count,
            "folder_path": self.folder_path,
            "parent_folder_id": self.parent_folder_id,
            "child_folder_count": self.child_folder_count,
            "is_search_folder": self.is_search_folder,
            "unread_percentage": self.get_unread_percentage(),
        }


@dataclass
class MailSearchCriteria:
    """Mail search criteria model"""

    subject_contains: Optional[str] = None
    body_contains: Optional[str] = None
    sender_contains: Optional[str] = None
    recipient_contains: Optional[str] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    importance: Optional[str] = None
    sensitivity: Optional[str] = None
    has_attachments: Optional[bool] = None
    categories: Optional[List[str]] = None
    status: Optional[MailStatus] = None
    folder_ids: Optional[List[str]] = None
    limit: Optional[int] = None
    offset: int = 0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        criteria = {}

        if self.subject_contains:
            criteria["subject_contains"] = self.subject_contains
        if self.body_contains:
            criteria["body_contains"] = self.body_contains
        if self.sender_contains:
            criteria["sender_contains"] = self.sender_contains
        if self.recipient_contains:
            criteria["recipient_contains"] = self.recipient_contains
        if self.date_from:
            criteria["date_from"] = self.date_from.isoformat()
        if self.date_to:
            criteria["date_to"] = self.date_to.isoformat()
        if self.importance:
            criteria["importance"] = self.importance
        if self.sensitivity:
            criteria["sensitivity"] = self.sensitivity
        if self.has_attachments is not None:
            criteria["has_attachments"] = self.has_attachments
        if self.categories:
            criteria["categories"] = self.categories
        if self.status:
            criteria["status"] = self.status.value
        if self.folder_ids:
            criteria["folder_ids"] = self.folder_ids
        if self.limit:
            criteria["limit"] = self.limit
        criteria["offset"] = self.offset

        return criteria


@dataclass
class MailSearchResult:
    """Mail search result model"""

    mails: List[MailItem]
    total_count: int
    folder_id: Optional[str] = None
    search_criteria: Optional[MailSearchCriteria] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "mails": [mail.to_dict() for mail in self.mails],
            "total_count": self.total_count,
            "folder_id": self.folder_id,
            "search_criteria": self.search_criteria.to_dict()
            if self.search_criteria
            else None,
        }
