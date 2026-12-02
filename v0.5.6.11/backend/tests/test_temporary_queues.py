import unittest
from datetime import datetime
from unittest.mock import patch

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app import models  # noqa: F401
from app.core.database import Base
from app.models.cluster import RabbitMQCluster
from app.models.component import RabbitMQQueue
from app.services.component_service import list_queues, list_queues_page
from app.services.temporary_queue_service import grouped_metric_scope, refresh_temporary_groups


class TemporaryQueueTests(unittest.TestCase):
    def test_first_match_materializes_and_preserves_group_across_discovery(self):
        engine = create_engine('sqlite://')
        Base.metadata.create_all(engine)
        now = datetime(2026, 1, 1)
        with Session(engine) as db, patch('app.services.temporary_queue_service.mark_queues_dirty'):
            db.add(RabbitMQCluster(id=1, name='cluster', environment='dev', dns='rabbit',
                                   api_username='user', api_password_encrypted=''))
            db.add_all([
                RabbitMQQueue(cluster_id=1, name='job-a', vhost='/'),
                RabbitMQQueue(cluster_id=1, name='job-a', vhost='service'),
                RabbitMQQueue(cluster_id=1, name='orders', vhost='/'),
                RabbitMQQueue(cluster_id=1, name='amq.gen-test', vhost='/'),
            ])
            refresh_temporary_groups(db, 1, ['^job-', '-a$'], now)
            db.commit()
            group = db.scalar(select(RabbitMQQueue).where(RabbitMQQueue.temporary_regex == '^job-'))
            members = list(db.scalars(select(RabbitMQQueue).where(RabbitMQQueue.temporary_group_id == group.id)))
            self.assertEqual({row.vhost for row in members}, {'/', 'service'})
            self.assertTrue(all(row.is_temporary for row in members))
            self.assertEqual(list_queues_page(db, cluster_id=1)['total'], 4)
            self.assertEqual([row.id for row in list_queues(db, cluster_id=1, search='^job-')], [group.id])

            group.description = 'Configuração a preservar'
            refresh_temporary_groups(db, 1, [], now)
            self.assertTrue(group.is_removed)
            self.assertTrue(all(row.temporary_group_id is None for row in members))
            refresh_temporary_groups(db, 1, ['^job-'], now)
            self.assertFalse(group.is_removed)
            self.assertEqual(group.description, 'Configuração a preservar')
            self.assertTrue(all(row.temporary_group_id == group.id for row in members))

    def test_group_scope_pairs_members_and_has_safe_empty_filter(self):
        scope = grouped_metric_scope([('rabbitmq_cluster', 'prod')], 'vhost', 'queue',
                                     [('/pay', 'tmp-two'), ('/', 'tmp-one')])
        self.assertEqual(scope, 'rabbitmq_cluster:prod AND ((vhost:/ AND queue:tmp-one) OR (vhost:/pay AND queue:tmp-two))')
        self.assertEqual(grouped_metric_scope([], 'vhost', 'queue', []), '(queue:* AND NOT queue:*)')
        with self.assertRaises(ValueError):
            grouped_metric_scope([], 'vhost', 'queue', [('/', 'tmp-*')])
