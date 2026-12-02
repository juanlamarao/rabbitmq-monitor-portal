from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.schemas.common import ORMModel


class QueueAppliedTemplateRead(ORMModel):
    template_id: int
    code: str
    enabled: bool
    is_customized: bool


class QueueRead(ORMModel):
    id: int
    cluster_id: int
    name: str
    vhost: str
    type: str | None = None
    durable: bool | None = None
    auto_delete: bool | None = None
    exclusive: bool | None = None
    state: str | None = None
    api_raw: dict[str, Any] | None = None
    description: str | None = None
    criticality: str | None = None
    owner_email: str | None = None
    journey: str | None = None
    service_name: str | None = None
    monitoring_schedule: str
    monitoring_custom_window: str | None = None
    dev_emails: list[str] | None = None
    notify_sre_ops: bool = False
    notify_ccbp: bool = False
    notify_vicci: bool = False
    vicci_email: str | None = None
    is_dead_letter: bool
    monitor_anomaly: bool
    monitor_enabled: bool
    is_temporary: bool
    temporary_regex: str | None = None
    is_removed: bool
    removed_at: datetime | None = None
    discovered_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    applied_templates: list[QueueAppliedTemplateRead] = Field(default_factory=list)
    sync_status: str = "not_configured"


class QueuePageRead(BaseModel):
    items: list[QueueRead]
    total: int
    page: int
    page_size: int
    total_pages: int


class QueueUpdate(BaseModel):
    description: str | None = None
    criticality: Literal["none", "low", "medium", "high", "critical"] | None = None
    owner_email: EmailStr | None = None
    journey: str | None = Field(default=None, max_length=255)
    service_name: str | None = Field(default=None, max_length=255)
    monitoring_schedule: str | None = Field(default=None, pattern="^(24x7|business_hour|seg-sex|custom)$")
    monitoring_custom_window: str | None = Field(default=None, max_length=255)
    dev_emails: list[EmailStr] | None = None
    notify_sre_ops: bool | None = None
    notify_ccbp: bool | None = None
    notify_vicci: bool | None = None
    vicci_email: EmailStr | None = None

    @field_validator("vicci_email", mode="before")
    @classmethod
    def reject_invalid_vicci_email(cls, value):
        if value is None or value == '':
            return None
        if not isinstance(value, str) or value != value.strip() or any(c in value for c in (',', ';', ' ', '\t', '\r', '\n')):
            raise ValueError('Grupo VICCI exige um único e-mail válido, sem separadores ou espaços.')
        return value
    is_dead_letter: bool | None = None
    monitor_anomaly: bool | None = None
    monitor_enabled: bool | None = None


class QueueDesiredTemplate(BaseModel):
    imported_from_zabbix: bool = False
    template_id: int
    enabled: bool = True
    overrides: dict[str, Any] | None = None


class QueueConfigurationSave(BaseModel):
    metadata: QueueUpdate
    templates: list[QueueDesiredTemplate]
