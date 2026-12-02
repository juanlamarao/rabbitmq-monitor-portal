from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.auth import is_admin
from app.core.config import settings
from app.models.access import EntraAccessGroup, EntraGroupCluster


def assigned_clusters(db: Session, identity: dict, *, edit: bool = False) -> set[int]:
    if is_admin(identity):
        return set()  # Admin não precisa de lista
    group_ids = [v.lower() for v in identity.get('groups', [])]
    if not group_ids:
        return set()
    statement = (select(EntraGroupCluster.cluster_id)
        .join(EntraAccessGroup,EntraAccessGroup.id==EntraGroupCluster.group_id)
        .where(EntraAccessGroup.object_id.in_(group_ids),EntraAccessGroup.is_active.is_(True),EntraAccessGroup.is_admin.is_(False)))
    if edit:
        statement = statement.where(EntraAccessGroup.can_edit.is_(True))
    return set(db.scalars(statement))


def editable_clusters(db: Session, identity: dict) -> set[int]:
    return assigned_clusters(db, identity, edit=True)


def readable_clusters(db: Session, identity: dict) -> set[int] | None:
    """None representa o acesso global explícito de um papel Entra."""
    if can_manage_cluster(identity):
        return None
    if settings.entra_sre_ops_app_role in (identity.get('roles') or []):
        if settings.entra_groups_source != 'graph' or identity.get('groups_status') == 'ok':
            return None
    return assigned_clusters(db, identity)


def can_edit_cluster(db: Session, identity: dict, cluster_id: int) -> bool:
    return is_admin(identity) or cluster_id in editable_clusters(db,identity)


def is_observability(identity: dict) -> bool:
    """Observability tem gestão de cluster, sem privilégios administrativos globais."""
    if identity.get('local'):
        return True
    if settings.entra_groups_source == 'graph' and identity.get('groups_status') != 'ok':
        return False
    group_id = settings.entra_observability_group_id.strip().lower()
    groups = {str(group).lower() for group in identity.get('groups', [])}
    roles = identity.get('roles') or []
    return bool(group_id and group_id in groups) or bool(
        settings.entra_observability_app_role and settings.entra_observability_app_role in roles
    )


def can_manage_cluster(identity: dict) -> bool:
    return is_admin(identity) or is_observability(identity)


def require_edit_cluster(db: Session, identity: dict, cluster_id: int):
    if not can_edit_cluster(db, identity, cluster_id):
        raise HTTPException(403, 'Usuário sem permissão de edição neste cluster.')
