# Copyright 2026
#
#    Licensed under the Apache License, Version 2.0 (the "License");
#    you may not use this file except in compliance with the License.
#    You may obtain a copy of the License at
#
#        http://www.apache.org/licenses/LICENSE-2.0
#
#    Unless required by applicable law or agreed to in writing, software
#    distributed under the License is distributed on an "AS IS" BASIS,
#    WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
#    See the License for the specific language governing permissions and
#    limitations under the License.

from unittest import mock

import oslo_messaging as messaging
from oslo_service import service

from magnum.common import rpc
from magnum.common import rpc_service
from magnum.tests import base


class RpcServiceTestCase(base.TestCase):

    def setUp(self):
        super(RpcServiceTestCase, self).setUp()
        # Ensure the process-level RPC client cache does not leak
        # state between tests.
        rpc_service._RPC_CLIENT_CACHE.clear()

    @mock.patch.object(rpc_service.profiler, 'setup', autospec=True)
    @mock.patch.object(rpc, 'get_server', autospec=True)
    @mock.patch.object(messaging, 'Target', autospec=True)
    def _create_service(self, mock_target, mock_get_server, mock_profiler,
                        topic='test-topic', server='test-server',
                        handlers=None, binary='magnum-test'):
        mock_target.return_value = 'target'
        mock_server = mock.Mock()
        mock_get_server.return_value = mock_server
        handlers = handlers or []

        svc = rpc_service.Service(topic, server, handlers, binary)

        return svc, mock_target, mock_get_server, mock_profiler, mock_server

    def test_init(self):
        (svc, mock_target, mock_get_server,
         mock_profiler, mock_server) = self._create_service()

        mock_target.assert_called_once_with(topic='test-topic',
                                            server='test-server')
        self.assertTrue(mock_get_server.called)
        self.assertEqual(mock_server, svc._server)
        self.assertEqual('magnum-test', svc.binary)
        mock_profiler.assert_called_once_with('magnum-test',
                                              rpc_service.CONF.host)

    def test_start(self):
        svc, _, _, _, mock_server = self._create_service()

        svc.start()

        mock_server.start.assert_called_once_with()

    @mock.patch.object(rpc_service.servicegroup, 'setup', autospec=True)
    @mock.patch.object(rpc_service.periodic, 'setup', autospec=True)
    def test_create_periodic_tasks_enabled(self, mock_periodic_setup,
                                           mock_servicegroup_setup):
        svc, _, _, _, _ = self._create_service()
        self.config(periodic_enable=True)

        svc.create_periodic_tasks()

        mock_periodic_setup.assert_called_once_with(
            rpc_service.CONF, svc.tg)
        mock_servicegroup_setup.assert_called_once_with(
            rpc_service.CONF, svc.binary, svc.tg)

    @mock.patch.object(rpc_service.servicegroup, 'setup', autospec=True)
    @mock.patch.object(rpc_service.periodic, 'setup', autospec=True)
    def test_create_periodic_tasks_disabled(self, mock_periodic_setup,
                                            mock_servicegroup_setup):
        svc, _, _, _, _ = self._create_service()
        self.config(periodic_enable=False)

        svc.create_periodic_tasks()

        mock_periodic_setup.assert_not_called()
        mock_servicegroup_setup.assert_called_once_with(
            rpc_service.CONF, svc.binary, svc.tg)

    def test_stop(self):
        svc, _, _, _, mock_server = self._create_service()

        with mock.patch.object(
                service.Service, 'stop', autospec=True) as mock_super_stop:
            svc.stop()

        mock_server.stop.assert_called_once_with()
        mock_super_stop.assert_called_once_with(svc)

    def test_stop_no_server(self):
        svc, _, _, _, _ = self._create_service()
        svc._server = None

        with mock.patch.object(
                service.Service, 'stop', autospec=True) as mock_super_stop:
            svc.stop()

        mock_super_stop.assert_called_once_with(svc)

    def test_stop_server_raises(self):
        svc, _, _, _, mock_server = self._create_service()
        mock_server.stop.side_effect = Exception('boom')

        with mock.patch.object(
                service.Service, 'stop', autospec=True) as mock_super_stop:
            svc.stop()

        mock_server.stop.assert_called_once_with()
        mock_super_stop.assert_called_once_with(svc)

    def test_wait(self):
        svc, _, _, _, mock_server = self._create_service()

        with mock.patch.object(
                service.Service, 'wait', autospec=True) as mock_super_wait:
            svc.wait()

        mock_server.wait.assert_called_once_with()
        mock_super_wait.assert_called_once_with(svc)

    def test_wait_no_server(self):
        svc, _, _, _, mock_server = self._create_service()
        svc._server = None

        with mock.patch.object(
                service.Service, 'wait', autospec=True) as mock_super_wait:
            svc.wait()

        mock_server.wait.assert_not_called()
        mock_super_wait.assert_called_once_with(svc)

    @mock.patch.object(rpc_service.profiler, 'setup', autospec=True)
    @mock.patch.object(rpc, 'get_server', autospec=True)
    @mock.patch.object(messaging, 'Target', autospec=True)
    def test_create_classmethod(self, mock_target, mock_get_server,
                                mock_profiler):
        mock_get_server.return_value = mock.Mock()

        svc = rpc_service.Service.create('topic', 'server', [], 'binary')

        self.assertIsInstance(svc, rpc_service.Service)
        self.assertEqual('binary', svc.binary)

    @mock.patch.object(rpc, 'get_client', autospec=True)
    @mock.patch.object(messaging, 'Target', autospec=True)
    def test_get_cached_client_creates_and_caches(self, mock_target,
                                                  mock_get_client):
        mock_target.return_value = 'target'
        mock_client = mock.Mock()
        mock_get_client.return_value = mock_client

        client1 = rpc_service._get_cached_client('topic', 'server', 60)
        client2 = rpc_service._get_cached_client('topic', 'server', 60)

        self.assertIs(client1, mock_client)
        self.assertIs(client1, client2)
        mock_get_client.assert_called_once()

    @mock.patch.object(rpc, 'get_client', autospec=True)
    @mock.patch.object(messaging, 'Target', autospec=True)
    def test_get_cached_client_distinct_keys(self, mock_target,
                                             mock_get_client):
        mock_target.return_value = 'target'
        mock_get_client.side_effect = [mock.Mock(), mock.Mock()]

        client1 = rpc_service._get_cached_client('topic1', 'server', 60)
        client2 = rpc_service._get_cached_client('topic2', 'server', 60)

        self.assertIsNot(client1, client2)
        self.assertEqual(2, mock_get_client.call_count)


class APITestCase(base.TestCase):

    def setUp(self):
        super(APITestCase, self).setUp()
        rpc_service._RPC_CLIENT_CACHE.clear()

    @mock.patch.object(rpc, 'get_client', autospec=True)
    @mock.patch.object(messaging, 'Target', autospec=True)
    def test_init_with_topic(self, mock_target, mock_get_client):
        mock_client = mock.Mock()
        mock_get_client.return_value = mock_client

        api = rpc_service.API(context='ctx', topic='my-topic',
                              server='my-server', timeout=30)

        self.assertEqual('ctx', api._context)
        self.assertEqual(mock_client, api._client)

    @mock.patch.object(rpc, 'get_client', autospec=True)
    @mock.patch.object(messaging, 'Target', autospec=True)
    def test_init_without_topic_defaults_empty_string(self, mock_target,
                                                      mock_get_client):
        mock_client = mock.Mock()
        mock_get_client.return_value = mock_client

        rpc_service.API(context='ctx', server='my-server')

        key = ('', 'my-server', None)
        self.assertIn(key, rpc_service._RPC_CLIENT_CACHE)

    @mock.patch.object(rpc, 'get_client', autospec=True)
    @mock.patch.object(messaging, 'Target', autospec=True)
    def test_call(self, mock_target, mock_get_client):
        mock_client = mock.Mock()
        mock_client.call.return_value = 'result'
        mock_get_client.return_value = mock_client

        api = rpc_service.API(context='ctx', topic='topic', server='server')
        result = api._call('some_method', foo='bar')

        mock_client.call.assert_called_once_with(
            'ctx', 'some_method', foo='bar')
        self.assertEqual('result', result)

    @mock.patch.object(rpc, 'get_client', autospec=True)
    @mock.patch.object(messaging, 'Target', autospec=True)
    def test_cast(self, mock_target, mock_get_client):
        mock_client = mock.Mock()
        mock_get_client.return_value = mock_client

        api = rpc_service.API(context='ctx', topic='topic', server='server')
        api._cast('some_method', foo='bar')

        mock_client.cast.assert_called_once_with(
            'ctx', 'some_method', foo='bar')

    @mock.patch.object(rpc, 'get_client', autospec=True)
    @mock.patch.object(messaging, 'Target', autospec=True)
    def test_echo(self, mock_target, mock_get_client):
        mock_client = mock.Mock()
        mock_get_client.return_value = mock_client

        api = rpc_service.API(context='ctx', topic='topic', server='server')
        api.echo('hello')

        mock_client.cast.assert_called_once_with(
            'ctx', 'echo', message='hello')
