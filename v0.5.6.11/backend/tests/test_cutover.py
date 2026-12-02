import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from fastapi.testclient import TestClient

from app.core.access import can_edit_cluster, readable_clusters
from app.providers.datadog.client import DatadogApiError, DatadogMonitorClient
from app.services.cutover_service import has_synced_replacement, require_confirmed_maintenance
from app.services.webhook_service import render_webhook_actions


class CutoverTests(unittest.TestCase):
    def test_private_cross_cluster_and_direct_binding_reads_are_denied(self):
        from app.main import app
        identity = {'local': False, 'groups_status': 'ok', 'groups': [], 'roles': []}
        with (
            patch('app.core.middleware.get_session', return_value=identity),
            patch('app.core.middleware.settings.entra_groups_source', 'token'),
            patch('app.core.middleware.readable_clusters', return_value={18}),
            patch('app.core.middleware.SessionLocal') as session,
        ):
            session.return_value.__enter__.return_value.scalar.return_value = 19
            client = TestClient(app)
            self.assertEqual(client.get('/clusters/19').status_code, 404)
            self.assertEqual(client.get('/components/queues/10/templates').status_code, 404)
            self.assertEqual(client.get('/components/queues/page?cluster_id=19').status_code, 404)
        with patch('app.core.middleware.get_session', return_value=None):
            self.assertEqual(TestClient(app).get('/public/queue-reference').status_code, 422)

    def test_scoped_user_and_global_sre_reader(self):
        db = Mock()
        identity = {'groups': [], 'groups_status': 'ok', 'roles': []}
        self.assertEqual(readable_clusters(db, identity), set())
        identity['roles'] = ['Portal.SREOps']
        self.assertIsNone(readable_clusters(db, identity))
        self.assertFalse(can_edit_cluster(db, identity, 123))

    def test_migrated_monitor_can_override_queue_sre_setting(self):
        queue = SimpleNamespace(notify_sre_ops=True, notify_ccbp=False, notify_vicci=False)
        templates = {'sre_ops': SimpleNamespace(url='https://example.invalid', name='SRE-OPS')}
        self.assertEqual(render_webhook_actions(Mock(), queue, templates, sre_ops_override=False), '')
        queue.notify_sre_ops = False
        self.assertEqual(render_webhook_actions(Mock(), queue, templates, sre_ops_override=True), '@webhook-SRE-OPS')

    def test_replacement_query_checks_same_queue_org_and_sync(self):
        db = Mock()
        binding = SimpleNamespace(queue_id=18)
        self.assertFalse(has_synced_replacement(db, binding, None))
        db.scalar.return_value = None
        self.assertFalse(has_synced_replacement(db, binding, 4))
        query = db.scalar.call_args.args[0].compile()
        self.assertIn('queue_monitor_templates.imported_from_zabbix IS false', str(query))
        self.assertIn('queue_monitor_templates.enabled IS true', str(query))
        self.assertIn('synced', query.params.values())
        self.assertIn(18, query.params.values())
        self.assertIn(4, query.params.values())

    def test_downtime_scopes_by_monitor_tag_and_cancel_by_id(self):
        client = DatadogMonitorClient(api_url='https://example.invalid', api_key='test', app_key='test')
        with patch.object(client, '_request', return_value={'data': {'id': 'test-id'}}) as request:
            self.assertEqual(client.schedule_cutover_downtime('portal-marker', 'portal_cutover:id-development-1'), 'test-id')
            arguments = request.call_args.kwargs['json_body']['data']['attributes']
            self.assertEqual(arguments['monitor_identifier']['monitor_tags'], ['portal_cutover:id-development-1'])
            self.assertEqual(arguments['scope'], '*')
            self.assertNotIn('end', arguments['schedule'])
        with patch.object(client, '_request', side_effect=DatadogApiError(404, 'missing')) as request:
            client.cancel_cutover_downtime('test-id')
            request.assert_called_once_with('DELETE', '/api/v2/downtime/test-id')

    def test_onboarding_blocks_publication_until_id_and_tag_are_present(self):
        db = Mock()
        cluster = SimpleNamespace(datadog_maintenance_requested=True, datadog_downtime_id=None,
                                  effective_datadog_maintenance_tag='portal_cutover:id-development-5')
        db.get.return_value = cluster
        monitor = SimpleNamespace(cluster_id=5, tags_json=[])
        with self.assertRaises(RuntimeError):
            require_confirmed_maintenance(db, monitor)
        cluster.datadog_downtime_id = 'dd-test-id'
        with self.assertRaises(RuntimeError):
            require_confirmed_maintenance(db, monitor)
        monitor.tags_json.append(cluster.effective_datadog_maintenance_tag)
        require_confirmed_maintenance(db, monitor)
