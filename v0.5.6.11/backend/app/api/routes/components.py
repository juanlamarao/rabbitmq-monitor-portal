from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy.orm import Session
from sqlalchemy import select
from pydantic import BaseModel
from app.core.auth import is_admin
from app.models.component import RabbitMQQueue
from app.models.monitor_template import QueueMonitorTemplate
from app.audit.service import create_audit_log
from app.services.cutover_service import has_synced_replacement
from app.services.datadog_sync_queue_service import mark_queues_dirty

from app.core.database import get_db
from app.schemas.bulk_actions import QueueBulkActionRequest, QueueBulkApplyRead, QueueBulkPreviewRead, QueueBulkPreviewRequest
from app.schemas.component import QueueRead, QueueUpdate, QueueConfigurationSave, QueuePageRead
from app.schemas.monitor_template import QueueMonitorTemplateCreate, QueueMonitorTemplateRead, QueueMonitorTemplateUpdate
from app.services.bulk_action_service import apply_bulk_action, preview_bulk_queues
from app.services.component_service import list_queues, list_queues_page, update_queue, save_queue_configuration
from app.services.template_service import (
    add_queue_template_binding,
    delete_queue_template_binding,
    list_queue_template_bindings,
    serialize_queue_template_binding,
    update_queue_template_binding,
)

router = APIRouter()

class MigrationBindingChange(BaseModel):
    mark_imported: bool = False
    sre_ops_disabled: bool | None = None


@router.put("/queues/{queue_id}/templates/{binding_id}/migration", response_model=QueueMonitorTemplateRead)
def route_migration_binding(queue_id: int, binding_id: int, payload: MigrationBindingChange,
                            request: Request, db: Session = Depends(get_db)):
    queue = db.scalar(select(RabbitMQQueue).where(RabbitMQQueue.id == queue_id).with_for_update())
    binding = db.scalar(select(QueueMonitorTemplate).where(
        QueueMonitorTemplate.id == binding_id, QueueMonitorTemplate.queue_id == queue_id,
    ).with_for_update())
    if not queue or not binding:
        raise HTTPException(404, 'Vínculo não encontrado.')
    if queue.is_temporary:
        raise HTTPException(409, 'Fila temporária.')
    if payload.mark_imported:
        if not is_admin(request.state.identity):
            raise HTTPException(403, 'A marcação de origem exige administrador.')
        binding.imported_from_zabbix = True
    if not binding.imported_from_zabbix:
        raise HTTPException(409, 'Vínculo não marcado como migrado.')
    if payload.sre_ops_disabled is not None:
        if payload.sre_ops_disabled and not has_synced_replacement(db, binding, queue.cluster.datadog_org_id):
            raise HTTPException(409, 'Sincronize um monitor personalizado dessa fila no Datadog primeiro.')
        binding.migration_sre_ops_disabled = payload.sre_ops_disabled
    mark_queues_dirty(db, [queue_id], 'migration_binding_updated')
    create_audit_log(db, entity_type='queue', entity_id=queue_id, action='migration_binding_updated',
                     after_data={'binding_id': binding_id, 'sre_ops_disabled': binding.migration_sre_ops_disabled})
    db.commit()
    return serialize_queue_template_binding(binding)


@router.get("/queues", response_model=list[QueueRead])
def route_list_queues(
    request: Request,
    cluster_id: int | None = None,
    include_removed: bool = False,
    removed_only: bool = False,
    search: str | None = Query(default=None, max_length=255),
    template_id: int | None = None,
    customized_only: bool = False,
    db: Session = Depends(get_db),
):
    return list_queues(
        db,
        cluster_id=cluster_id,
        cluster_ids=request.state.readable_clusters,
        include_removed=include_removed,
        removed_only=removed_only,
        search=search,
        template_id=template_id,
        customized_only=customized_only,
    )


@router.get("/queues/page", response_model=QueuePageRead)
def route_queues_page(
    request: Request,
    cluster_id: int = Query(..., ge=1),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    removed_only: bool = False,
    search: str | None = Query(default=None, max_length=255),
    template_id: int | None = None,
    customized_only: bool = False,
    db: Session = Depends(get_db),
):
    scope = request.state.readable_clusters
    if scope is not None and cluster_id not in scope:
        raise HTTPException(status_code=404, detail="Cluster não encontrado.")
    return list_queues_page(db, cluster_id=cluster_id, page=page, page_size=page_size,
        removed_only=removed_only, search=search, template_id=template_id,
        customized_only=customized_only)


@router.post("/queues/bulk/preview", response_model=QueueBulkPreviewRead)
def route_preview_bulk_queues(payload: QueueBulkPreviewRequest, db: Session = Depends(get_db)):
    return preview_bulk_queues(db, payload.filters)


@router.post("/queues/bulk/apply", response_model=QueueBulkApplyRead)
def route_apply_bulk_queues(payload: QueueBulkActionRequest, db: Session = Depends(get_db)):
    return apply_bulk_action(db, payload)


@router.put("/queues/{queue_id}", response_model=QueueRead)
def route_update_queue(queue_id: int, payload: QueueUpdate, db: Session = Depends(get_db)):
    return update_queue(db, queue_id, payload)


@router.put("/queues/{queue_id}/configuration", response_model=QueueRead)
def route_save_queue_configuration(queue_id: int, payload: QueueConfigurationSave, request: Request,
                                   db: Session = Depends(get_db)):
    return save_queue_configuration(db, queue_id, payload, can_mark_migration=is_admin(request.state.identity))


@router.get("/queues/{queue_id}/templates", response_model=list[QueueMonitorTemplateRead])
def route_list_queue_templates(queue_id: int, db: Session = Depends(get_db)):
    return list_queue_template_bindings(db, queue_id)


@router.get("/queues/{queue_id}/temporary-members")
def route_list_temporary_members(queue_id: int, db: Session = Depends(get_db)):
    group = db.get(RabbitMQQueue, queue_id)
    if not group or group.temporary_regex is None:
        raise HTTPException(404, 'Grupo de filas temporárias não encontrado.')
    rows = db.execute(select(RabbitMQQueue.name, RabbitMQQueue.vhost).where(
        RabbitMQQueue.cluster_id == group.cluster_id,
        RabbitMQQueue.temporary_group_id == group.id,
        RabbitMQQueue.is_removed.is_(False),
    ).order_by(RabbitMQQueue.vhost, RabbitMQQueue.name))
    return [{'name': name, 'vhost': vhost} for name, vhost in rows]


@router.post("/queues/{queue_id}/templates", response_model=QueueMonitorTemplateRead, status_code=status.HTTP_201_CREATED)
def route_add_queue_template(queue_id: int, payload: QueueMonitorTemplateCreate, db: Session = Depends(get_db)):
    return add_queue_template_binding(db, queue_id, payload)


@router.put("/queues/{queue_id}/templates/{binding_id}", response_model=QueueMonitorTemplateRead)
def route_update_queue_template(queue_id: int, binding_id: int, payload: QueueMonitorTemplateUpdate, db: Session = Depends(get_db)):
    return update_queue_template_binding(db, queue_id, binding_id, payload)


@router.delete("/queues/{queue_id}/templates/{binding_id}", status_code=status.HTTP_204_NO_CONTENT)
def route_delete_queue_template(queue_id: int, binding_id: int, db: Session = Depends(get_db)):
    delete_queue_template_binding(db, queue_id, binding_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
