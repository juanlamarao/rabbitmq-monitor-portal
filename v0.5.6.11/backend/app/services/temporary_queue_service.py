"""Mantém um grupo estável para cada regex explícito e seus membros."""

import re
from hashlib import sha256

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.component import RabbitMQQueue
from app.models.generated_monitor import GeneratedMonitor
from app.services.datadog_sync_queue_service import mark_queues_dirty


def refresh_temporary_groups(db: Session, cluster_id: int, patterns: list[str], now) -> None:
    rules = {}
    for pattern in patterns:
        if pattern == '^$':
            continue
        try:
            rules[pattern] = re.compile(pattern)
        except re.error:
            continue
    db.flush()
    queues = list(db.scalars(select(RabbitMQQueue).where(RabbitMQQueue.cluster_id == cluster_id)))
    groups = {queue.temporary_regex: queue for queue in queues if queue.temporary_regex is not None}
    dirty = set()
    for pattern in rules:
        if pattern not in groups:
            group = RabbitMQQueue(
                cluster_id=cluster_id, name='regex-' + sha256(pattern.encode()).hexdigest(),
                vhost='__portal_regex__', temporary_regex=pattern, discovered_at=now,
            )
            db.add(group)
            groups[pattern] = group
        elif groups[pattern].is_removed:
            group = groups[pattern]
            group.is_removed = False
            group.removed_at = None
            dirty.add(group.id)
    db.flush()

    for pattern, group in groups.items():
        if pattern not in rules and not group.is_removed:
            group.is_removed = True
            group.removed_at = now
            dirty.add(group.id)

    for queue in queues:
        if queue.temporary_regex is not None:
            continue
        pattern = next((pattern for pattern, compiled in rules.items() if compiled.search(queue.name)), None)
        group_id = groups[pattern].id if pattern and not queue.is_removed else None
        if queue.temporary_group_id != group_id:
            dirty.update((queue.temporary_group_id, group_id))
            queue.temporary_group_id = group_id
        temporary = bool(pattern or queue.name.startswith(('amq.gen-', 'amq.rabbitmq.reply-to'))
                         or queue.exclusive or queue.auto_delete)
        if queue.is_temporary != temporary:
            queue.is_temporary = temporary
            dirty.add(queue.id)

    db.flush()
    mark_queues_dirty(db, dirty, 'temporary_queue_group_changed')


def grouped_metric_scope(dimensions: list[tuple[str, str]], vhost_key: str, queue_key: str,
                         members: list[tuple[str, str]]) -> str:
    """Cada par fica junto para preservar o vhost de origem sem ampliar o escopo."""
    def exact_fragment(key: str, value: str) -> str:
        if not re.fullmatch(r'[a-zA-Z][a-zA-Z0-9_.-]*', key) or not re.fullmatch(r'[a-zA-Z0-9_./:@-]+', value):
            raise ValueError(f'Valor incompatível com filtro exato do Datadog na dimensão {key}.')
        return f'{key}:{value}'

    fixed = [exact_fragment(key, value) for key, value in dimensions]
    matches = [f'({exact_fragment(vhost_key, vhost)} AND {exact_fragment(queue_key, name)})'
               for vhost, name in sorted(set(members))]
    match_any_queue = exact_fragment(queue_key, 'member').split(':', 1)[0] + ':*'
    selector = '(' + ' OR '.join(matches) + ')' if matches else f'({match_any_queue} AND NOT {match_any_queue})'
    return ' AND '.join([*fixed, selector])


def retire_group_monitor(db: Session, queue_id: int, binding_id: int) -> None:
    monitor = db.scalar(select(GeneratedMonitor).where(
        GeneratedMonitor.queue_id == queue_id,
        GeneratedMonitor.provider == 'datadog',
        GeneratedMonitor.grouping_key == f'queue_template:{binding_id}',
        GeneratedMonitor.is_active.is_(True),
    ))
    if monitor:
        monitor.is_active = bool(monitor.external_monitor_id or monitor.external_id)
        monitor.sync_status = 'pending_delete' if monitor.is_active else 'deleted'
        monitor.status = monitor.sync_status
