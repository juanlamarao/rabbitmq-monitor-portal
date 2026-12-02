"""Manutenção Datadog por cluster e proteção de acionamento na migração."""

from fastapi import HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.cluster import RabbitMQCluster
from app.models.component import RabbitMQQueue
from app.models.generated_monitor import GeneratedMonitor
from app.models.monitor_template import QueueMonitorTemplate, MonitorTemplate
from app.providers.datadog.client import DatadogApiError


def maintenance_tag(cluster: RabbitMQCluster) -> str:
    return cluster.effective_datadog_maintenance_tag


def has_synced_replacement(db: Session, binding: QueueMonitorTemplate, org_id: int | None) -> bool:
    if org_id is None:
        return False
    return bool(db.scalar(
        select(GeneratedMonitor.id)
        .join(QueueMonitorTemplate, GeneratedMonitor.grouping_key == func.concat('queue_template:', QueueMonitorTemplate.id))
        .join(MonitorTemplate, MonitorTemplate.id == QueueMonitorTemplate.template_id)
        .join(RabbitMQQueue, RabbitMQQueue.id == QueueMonitorTemplate.queue_id)
        .where(
            GeneratedMonitor.queue_id == binding.queue_id,
            GeneratedMonitor.datadog_org_id == org_id,
            GeneratedMonitor.provider == 'datadog',
            GeneratedMonitor.sync_status == 'synced',
            GeneratedMonitor.is_active.is_(True),
            GeneratedMonitor.external_monitor_id.is_not(None),
            QueueMonitorTemplate.queue_id == binding.queue_id,
            QueueMonitorTemplate.imported_from_zabbix.is_(False),
            QueueMonitorTemplate.enabled.is_(True),
            MonitorTemplate.is_active.is_(True),
            RabbitMQQueue.monitor_enabled.is_(True),
            RabbitMQQueue.is_removed.is_(False),
        ).limit(1)
    ))


def require_confirmed_maintenance(db: Session, monitor: GeneratedMonitor) -> None:
    if monitor.cluster_id is None:
        return
    cluster = db.get(RabbitMQCluster, monitor.cluster_id, populate_existing=True)
    if cluster and cluster.datadog_maintenance_requested and (
        not cluster.datadog_downtime_id or maintenance_tag(cluster) not in (monitor.tags_json or [])
    ):
        raise RuntimeError("A manutenção do cluster precisa estar confirmada antes de publicar o monitor.")


def set_maintenance(db: Session, cluster_id: int, enabled: bool) -> RabbitMQCluster:
    from app.audit.service import create_audit_log
    from app.services.datadog_sync_service import _get_client

    cluster = db.scalar(select(RabbitMQCluster).where(RabbitMQCluster.id == cluster_id).with_for_update())
    if cluster is None:
        raise HTTPException(404, 'Cluster não encontrado.')
    if not cluster.datadog_org:
        raise HTTPException(409, 'Associe uma organização Datadog primeiro.')
    if not enabled and not cluster.datadog_maintenance_requested:
        return cluster
    client = _get_client(cluster.datadog_org)
    tag = maintenance_tag(cluster)
    if enabled:
        applied = db.scalars(select(GeneratedMonitor.last_applied_config).where(
            GeneratedMonitor.cluster_id == cluster_id,
            GeneratedMonitor.datadog_org_id == cluster.datadog_org_id,
            GeneratedMonitor.provider == 'datadog',
            GeneratedMonitor.is_active.is_(True),
            or_(GeneratedMonitor.external_monitor_id.is_not(None), GeneratedMonitor.external_id.is_not(None)),
        ))
        if any(tag not in ((config or {}).get('tags') or []) for config in applied):
            raise HTTPException(409, 'Aguarde a sincronização da tag em todos os monitores do cluster.')
    marker = f"RabbitMQ Monitor Portal cutover {settings.app_env}/{cluster.id}"
    try:
        ids = client.find_cutover_downtimes(marker, tag)
        if enabled and not ids:
            ids = [client.schedule_cutover_downtime(marker, tag)]
        if not enabled:
            if cluster.datadog_downtime_id and cluster.datadog_downtime_id not in ids:
                ids.append(cluster.datadog_downtime_id)
            for downtime_id in ids:
                client.cancel_cutover_downtime(downtime_id)
    except DatadogApiError as exc:
        raise HTTPException(502, f"Falha ao atualizar a manutenção no Datadog ({exc.status_code}).") from exc
    cluster.datadog_downtime_id = ids[0] if enabled else None
    cluster.datadog_maintenance_requested = enabled
    if enabled:
        from app.services.datadog_sync_queue_service import mark_queues_dirty

        queue_ids = list(db.scalars(select(RabbitMQQueue.id).where(RabbitMQQueue.cluster_id == cluster.id)))
        mark_queues_dirty(db, queue_ids, 'cluster_maintenance_enabled')
    create_audit_log(db, entity_type='cluster', entity_id=cluster_id, action='maintenance_enabled' if enabled else 'maintenance_disabled',
                     summary=f'Manutenção Datadog do cluster {cluster.name}', after_data={'enabled': enabled, 'tag': tag})
    db.commit()
    return cluster
