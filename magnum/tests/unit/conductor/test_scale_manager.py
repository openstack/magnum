# Copyright 2015 Huawei Technologies Co.,LTD.
#
# Licensed under the Apache License, Version 2.0 (the "License"); you may
# not use this file except in compliance with the License. You may obtain
# a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
# WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
# License for the specific language governing permissions and limitations
# under the License.

import tempfile
from unittest import mock

from requests_mock.contrib import fixture

from magnum.common import exception
from magnum.conductor import scale_manager
from magnum.drivers.common.k8s_scale_manager import K8sScaleManager
from magnum.tests import base


class TestK8sScaleManager(base.TestCase):

    def setUp(self):
        super(TestK8sScaleManager, self).setUp()
        self.requests_mock = self.useFixture(fixture.Fixture())

    @mock.patch('magnum.objects.Cluster.get_by_uuid', autospec=True)
    @mock.patch('magnum.conductor.k8s_api.create_client_files', autospec=True)
    def test_get_hosts_with_container(
            self, mock_create_client_files, mock_get):
        mock_cluster = mock.MagicMock()
        mock_cluster.api_address = "https://foobar.com:6443"

        mock_create_client_files.return_value = (
            tempfile.NamedTemporaryFile(),
            tempfile.NamedTemporaryFile(),
            tempfile.NamedTemporaryFile()
        )

        self.requests_mock.register_uri(
            'GET',
            f"{mock_cluster.api_address}/api/v1/namespaces/default/pods",
            json={
                'items': [
                    {
                        'spec': {
                            'node_name': 'node1',
                        }
                    },
                    {
                        'spec': {
                            'node_name': 'node2',
                        }
                    }
                ]
            },
        )

        mgr = K8sScaleManager(
            mock.MagicMock(), mock.MagicMock(), mock.MagicMock())
        hosts = mgr._get_hosts_with_container(
            mock.MagicMock(), mock_cluster)
        self.assertEqual(hosts, {'node1', 'node2'})


class TestScaleManager(base.TestCase):

    def setUp(self):
        super(TestScaleManager, self).setUp()
        self.context = mock.MagicMock()
        self.osclient = mock.MagicMock()

    def _make_manager(self, old_node_count, new_node_count,
                      stack_id='fake_stack_id'):
        new_cluster = mock.MagicMock()
        new_cluster.uuid = 'fake_uuid'
        new_cluster.node_count = new_node_count
        new_cluster.stack_id = stack_id

        old_cluster = mock.MagicMock()
        old_cluster.node_count = old_node_count

        with mock.patch('magnum.objects.Cluster.get_by_uuid',
                        return_value=old_cluster, autospec=True):
            manager = scale_manager.ScaleManager(
                self.context, self.osclient, new_cluster)

        return manager, old_cluster, new_cluster

    def test_init(self):
        manager, old_cluster, new_cluster = self._make_manager(5, 3)

        self.assertEqual(self.context, manager.context)
        self.assertEqual(self.osclient, manager.osclient)
        self.assertEqual(old_cluster, manager.old_cluster)
        self.assertEqual(new_cluster, manager.new_cluster)

    def test_is_scale_down_true(self):
        manager, _, _ = self._make_manager(5, 3)
        self.assertTrue(manager._is_scale_down())

    def test_is_scale_down_false(self):
        manager, _, _ = self._make_manager(3, 5)
        self.assertFalse(manager._is_scale_down())

    def test_get_num_of_removal(self):
        manager, _, _ = self._make_manager(5, 3)
        self.assertEqual(2, manager._get_num_of_removal())

    def test_get_removal_nodes_not_scale_down(self):
        manager, _, _ = self._make_manager(3, 5)
        self.assertEqual([], manager.get_removal_nodes(['host1']))

    def test_get_removal_nodes_no_hosts_raises(self):
        manager, _, _ = self._make_manager(
            5, 3, stack_id='fake_stack_id')

        self.assertRaises(
            exception.MagnumException, manager.get_removal_nodes, None)

    def test_get_removal_nodes(self):
        manager, _, _ = self._make_manager(5, 3)
        manager._get_hosts_with_container = mock.MagicMock(
            return_value=set())

        hosts = ['host1', 'host2']
        result = manager.get_removal_nodes(hosts)

        self.assertEqual(sorted(hosts), sorted(result))

    def test_get_removal_nodes_warns_on_insufficient_empty_hosts(self):
        # old_node_count - new_node_count == 3, but only 2 hosts have
        # no container running, so removal should include a non-empty
        # host and a warning should be logged.
        manager, _, _ = self._make_manager(5, 2)
        manager._get_hosts_with_container = mock.MagicMock(
            return_value={'host1'})

        hosts = ['host1', 'host2', 'host3']

        with mock.patch.object(
                scale_manager, 'LOG', autospec=True) as mock_log:
            result = manager.get_removal_nodes(hosts)
            self.assertTrue(mock_log.warning.called)

        self.assertEqual(sorted(['host2', 'host3']), sorted(result))

    def test_get_hosts_with_container_not_implemented(self):
        manager, _, _ = self._make_manager(5, 3)
        self.assertIsNone(
            manager._get_hosts_with_container(self.context, mock.MagicMock()))


class TestGetScaleManager(base.TestCase):

    @mock.patch(
        'magnum.drivers.common.driver.Driver.get_driver_for_cluster',
        autospec=True)
    def test_get_scale_manager(self, mock_get_driver):
        context = mock.MagicMock()
        osclient = mock.MagicMock()
        cluster = mock.MagicMock()

        mock_driver = mock.MagicMock()
        expected_manager = mock.MagicMock()
        mock_driver.get_scale_manager.return_value = expected_manager
        mock_get_driver.return_value = mock_driver

        result = scale_manager.get_scale_manager(context, osclient, cluster)

        mock_get_driver.assert_called_once_with(context, cluster)
        mock_driver.get_scale_manager.assert_called_once_with(
            context, osclient, cluster)
        self.assertEqual(expected_manager, result)
