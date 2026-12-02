from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool
from app.services.cutover_service import set_maintenance
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.cluster import ClusterCreate, ClusterRead, ClusterUpdate
from app.schemas.job import JobHistoryRead
from app.services.cluster_service import (
    create_cluster,
    get_cluster,
    list_clusters,
    test_cluster_connection,
    update_cluster,
)
from app.services.job_service import enqueue_cluster_discovery_job

router = APIRouter()


@router.get("", response_model=list[ClusterRead])
def route_list_clusters(request: Request, db: Session = Depends(get_db)):
    return list_clusters(db, cluster_ids=request.state.readable_clusters)


@router.post("", response_model=ClusterRead, status_code=201)
async def route_create_cluster(payload: ClusterCreate, db: Session = Depends(get_db)):
    if payload.datadog_maintenance_tag and payload.datadog_maintenance_tag.startswith('portal_cutover:id-'):
        raise HTTPException(422, 'O prefixo portal_cutover:id- é reservado.')
    cluster = await create_cluster(db, payload)
    if cluster.datadog_maintenance_requested:
        cluster_id = cluster.id
        try:
            return await run_in_threadpool(set_maintenance, db, cluster_id, True)
        except HTTPException as exc:
            if exc.status_code != 502:
                raise
            db.rollback()
            return get_cluster(db, cluster_id)
    return cluster


class MaintenanceRequest(BaseModel):
    enabled: bool


@router.put("/{cluster_id}/maintenance", response_model=ClusterRead)
def route_maintenance(cluster_id: int, payload: MaintenanceRequest, db: Session = Depends(get_db)):
    return set_maintenance(db, cluster_id, payload.enabled)


@router.get("/{cluster_id}", response_model=ClusterRead)
def route_get_cluster(cluster_id: int, db: Session = Depends(get_db)):
    return get_cluster(db, cluster_id)


@router.put("/{cluster_id}", response_model=ClusterRead)
async def route_update_cluster(cluster_id: int, payload: ClusterUpdate, db: Session = Depends(get_db)):
    return await update_cluster(db, cluster_id, payload)


@router.post("/{cluster_id}/test-connection")
async def route_test_cluster_connection(cluster_id: int, db: Session = Depends(get_db)):
    return await test_cluster_connection(db, cluster_id)


@router.post("/{cluster_id}/discover-queues", response_model=JobHistoryRead, status_code=202)
def route_discover_queues(cluster_id: int, db: Session = Depends(get_db)):
    job, _ = enqueue_cluster_discovery_job(db, cluster_id, source="cluster_screen", skip_if_active=True)
    return job
