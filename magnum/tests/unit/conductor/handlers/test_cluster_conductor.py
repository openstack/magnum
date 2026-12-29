# Copyright 2024 Magnum contributors. All rights reserved.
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

from unittest import mock

from pycadf import cadftaxonomy as taxonomy

from magnum.common import exception
from magnum.conductor.handlers import cluster_conductor
from magnum.objects import fields
from magnum.tests import base


class FakeDriverException(Exception):
    """Stand-in for an arbitrary error raised deep inside a driver call."""


class TestHandler(base.TestCase):

    def setUp(self):
        super(TestHandler, self).setUp()
        self.handler = cluster_conductor.Handler()

    # cluster_create

    @mock.patch.object(cluster_conductor, 'driver', autospec=True)
    @mock.patch.object(cluster_conductor, 'cert_manager', autospec=True)
    @mock.patch.object(cluster_conductor, 'conductor_utils', autospec=True)
    def test_cluster_create(self, mock_conductor_utils, mock_cert_manager,
                            mock_driver):
        cluster = mock.MagicMock()
        master_ng = mock.MagicMock()
        minion_ng = mock.MagicMock()
        mock_conductor_utils._get_nodegroup_object.side_effect = [
            master_ng, minion_ng]
        cluster.stack_id = 'stack-id'
        ng1 = mock.MagicMock()
        ng2 = mock.MagicMock()
        cluster.nodegroups = [ng1, ng2]
        mock_cluster_driver = mock.MagicMock()
        mock_driver.Driver.get_driver_for_cluster.return_value = (
            mock_cluster_driver)

        result = self.handler.cluster_create(self.context, cluster, 1, 2,
                                             60)

        self.assertEqual(fields.ClusterStatus.CREATE_IN_PROGRESS,
                         cluster.status)
        self.assertIsNone(cluster.status_reason)
        cluster.create.assert_called_once()
        master_ng.create.assert_called_once()
        minion_ng.create.assert_called_once()
        mock_cert_manager.generate_certificates_to_cluster.\
            assert_called_once_with(cluster, context=self.context)
        mock_driver.Driver.get_driver_for_cluster.assert_called_once_with(
            self.context, cluster)
        mock_cluster_driver.create_cluster.assert_called_once_with(
            self.context, cluster, 60)
        cluster.save.assert_called_once()
        self.assertEqual('stack-id', ng1.stack_id)
        self.assertEqual('stack-id', ng2.stack_id)
        ng1.save.assert_called_once()
        ng2.save.assert_called_once()
        self.assertEqual(cluster, result)

    @mock.patch.object(cluster_conductor, 'driver', autospec=True)
    @mock.patch.object(cluster_conductor, 'cert_manager', autospec=True)
    @mock.patch.object(cluster_conductor, 'conductor_utils', autospec=True)
    def test_cluster_create_failed(self, mock_conductor_utils,
                                   mock_cert_manager, mock_driver):
        cluster = mock.MagicMock()
        cluster.nodegroups = []
        mock_conductor_utils._get_nodegroup_object.side_effect = [
            mock.MagicMock(), mock.MagicMock()]
        mock_cluster_driver = mock.MagicMock()
        mock_driver.Driver.get_driver_for_cluster.return_value = (
            mock_cluster_driver)
        mock_cluster_driver.create_cluster.side_effect = FakeDriverException(
            'create boom')

        self.assertRaises(FakeDriverException, self.handler.cluster_create,
                          self.context, cluster, 1, 2, 60)

        self.assertEqual(fields.ClusterStatus.CREATE_FAILED, cluster.status)
        self.assertEqual('create boom', cluster.status_reason)
        cluster.save.assert_called_once()
        mock_conductor_utils.notify_about_cluster_operation.\
            assert_called_with(
                self.context, taxonomy.ACTION_CREATE,
                taxonomy.OUTCOME_FAILURE, cluster)

    @mock.patch.object(cluster_conductor, 'driver', autospec=True)
    @mock.patch.object(cluster_conductor, 'cert_manager', autospec=True)
    @mock.patch.object(cluster_conductor, 'conductor_utils', autospec=True)
    def test_cluster_create_cert_failed(self, mock_conductor_utils,
                                        mock_cert_manager, mock_driver):
        cluster = mock.MagicMock()
        mock_conductor_utils._get_nodegroup_object.side_effect = [
            mock.MagicMock(), mock.MagicMock()]
        mock_cert_manager.generate_certificates_to_cluster.side_effect = (
            FakeDriverException('cert boom'))

        self.assertRaises(FakeDriverException, self.handler.cluster_create,
                          self.context, cluster, 1, 2, 60)

        self.assertEqual(fields.ClusterStatus.CREATE_FAILED, cluster.status)
        self.assertEqual('cert boom', cluster.status_reason)
        cluster.save.assert_called_once()
        mock_driver.Driver.get_driver_for_cluster.assert_not_called()

    # cluster_update

    @mock.patch.object(cluster_conductor, 'conductor_utils', autospec=True)
    @mock.patch.object(cluster_conductor, 'clients', autospec=True)
    def test_cluster_update_invalid_status(self, mock_clients,
                                           mock_conductor_utils):
        cluster = mock.MagicMock()
        cluster.status = fields.ClusterStatus.CREATE_IN_PROGRESS

        self.assertRaises(exception.NotSupported,
                          self.handler.cluster_update,
                          self.context, cluster, 3, None, None)

        mock_conductor_utils.notify_about_cluster_operation.\
            assert_called_once_with(
                self.context, taxonomy.ACTION_UPDATE,
                taxonomy.OUTCOME_FAILURE, cluster)

    @mock.patch.object(cluster_conductor, 'conductor_utils', autospec=True)
    @mock.patch.object(cluster_conductor, 'clients', autospec=True)
    def test_cluster_update_no_change(self, mock_clients,
                                      mock_conductor_utils):
        cluster = mock.MagicMock()
        cluster.status = fields.ClusterStatus.CREATE_COMPLETE
        cluster.health_status = 'HEALTHY'
        cluster.health_status_reason = {}
        worker_ng = mock.MagicMock()
        worker_ng.node_count = 3
        cluster.default_ng_worker = worker_ng

        result = self.handler.cluster_update(
            self.context, cluster, 3, 'HEALTHY', {})

        self.assertIsNone(result)
        cluster.save.assert_not_called()

    @mock.patch.object(cluster_conductor, 'conductor_utils', autospec=True)
    @mock.patch.object(cluster_conductor, 'clients', autospec=True)
    def test_cluster_update_health_only(self, mock_clients,
                                        mock_conductor_utils):
        cluster = mock.MagicMock()
        cluster.status = fields.ClusterStatus.CREATE_COMPLETE
        cluster.health_status = 'HEALTHY'
        cluster.health_status_reason = {}
        worker_ng = mock.MagicMock()
        worker_ng.node_count = 3
        cluster.default_ng_worker = worker_ng

        result = self.handler.cluster_update(
            self.context, cluster, 3, 'UNHEALTHY', {'reason': 'bad'})

        self.assertEqual('UNHEALTHY', cluster.health_status)
        self.assertEqual({'reason': 'bad'}, cluster.health_status_reason)
        cluster.save.assert_called_once()
        self.assertEqual(cluster, result)

    @mock.patch.object(cluster_conductor, 'driver', autospec=True)
    @mock.patch.object(cluster_conductor, 'scale_manager', autospec=True)
    @mock.patch.object(cluster_conductor, 'conductor_utils', autospec=True)
    @mock.patch.object(cluster_conductor, 'clients', autospec=True)
    def test_cluster_update_resize(self, mock_clients, mock_conductor_utils,
                                   mock_scale_manager, mock_driver):
        cluster = mock.MagicMock()
        cluster.status = fields.ClusterStatus.CREATE_COMPLETE
        cluster.health_status = 'HEALTHY'
        cluster.health_status_reason = {}
        worker_ng = mock.MagicMock()
        worker_ng.node_count = 3
        cluster.default_ng_worker = worker_ng
        ct = mock.MagicMock()
        mock_conductor_utils.retrieve_cluster_template.return_value = ct
        mock_cluster_driver = mock.MagicMock()
        mock_driver.Driver.get_driver.return_value = mock_cluster_driver

        result = self.handler.cluster_update(
            self.context, cluster, 5, 'HEALTHY', {})

        mock_scale_manager.get_scale_manager.assert_called_once_with(
            self.context, mock_clients.OpenStackClients.return_value,
            cluster)
        mock_driver.Driver.get_driver.assert_called_once_with(
            ct.server_type, ct.cluster_distro, ct.coe, ct.driver)
        self.assertEqual(5, worker_ng.node_count)
        worker_ng.save.assert_called_once()
        mock_cluster_driver.update_cluster.assert_called_once_with(
            self.context, cluster,
            mock_scale_manager.get_scale_manager.return_value, False)
        self.assertEqual(fields.ClusterStatus.UPDATE_IN_PROGRESS,
                         cluster.status)
        self.assertIsNone(cluster.status_reason)
        cluster.save.assert_called_once()
        self.assertEqual(cluster, result)

    @mock.patch.object(cluster_conductor, 'driver', autospec=True)
    @mock.patch.object(cluster_conductor, 'scale_manager', autospec=True)
    @mock.patch.object(cluster_conductor, 'conductor_utils', autospec=True)
    @mock.patch.object(cluster_conductor, 'clients', autospec=True)
    def test_cluster_update_resize_failed(self, mock_clients,
                                          mock_conductor_utils,
                                          mock_scale_manager, mock_driver):
        cluster = mock.MagicMock()
        cluster.status = fields.ClusterStatus.CREATE_COMPLETE
        cluster.health_status = 'HEALTHY'
        cluster.health_status_reason = {}
        worker_ng = mock.MagicMock()
        worker_ng.node_count = 3
        cluster.default_ng_worker = worker_ng
        mock_cluster_driver = mock.MagicMock()
        mock_driver.Driver.get_driver.return_value = mock_cluster_driver
        mock_cluster_driver.update_cluster.side_effect = FakeDriverException(
            'update boom')

        self.assertRaises(FakeDriverException, self.handler.cluster_update,
                          self.context, cluster, 5, 'HEALTHY', {})

        self.assertEqual(fields.ClusterStatus.UPDATE_FAILED, cluster.status)
        self.assertEqual('update boom', cluster.status_reason)
        cluster.save.assert_called_once()
        self.assertEqual(3, worker_ng.node_count)
        # Once to set the new node_count, once more to restore the old one.
        self.assertEqual(2, worker_ng.save.call_count)

    # cluster_delete

    @mock.patch.object(cluster_conductor, 'driver', autospec=True)
    @mock.patch.object(cluster_conductor, 'conductor_utils', autospec=True)
    @mock.patch.object(cluster_conductor, 'objects', autospec=True)
    def test_cluster_delete(self, mock_objects, mock_conductor_utils,
                            mock_driver):
        cluster = mock.MagicMock()
        mock_objects.Cluster.get_by_uuid.return_value = cluster
        ct = mock.MagicMock()
        mock_conductor_utils.retrieve_cluster_template.return_value = ct
        mock_cluster_driver = mock.MagicMock()
        mock_driver.Driver.get_driver.return_value = mock_cluster_driver

        result = self.handler.cluster_delete(self.context, cluster.uuid)

        mock_objects.Cluster.get_by_uuid.assert_called_once_with(
            self.context, cluster.uuid)
        mock_driver.Driver.get_driver.assert_called_once_with(
            ct.server_type, ct.cluster_distro, ct.coe, ct.driver)
        mock_cluster_driver.delete_cluster.assert_called_once_with(
            self.context, cluster)
        self.assertEqual(fields.ClusterStatus.DELETE_IN_PROGRESS,
                         cluster.status)
        self.assertIsNone(cluster.status_reason)
        cluster.save.assert_called_once()
        self.assertIsNone(result)

    @mock.patch.object(cluster_conductor, 'driver', autospec=True)
    @mock.patch.object(cluster_conductor, 'conductor_utils', autospec=True)
    @mock.patch.object(cluster_conductor, 'objects', autospec=True)
    def test_cluster_delete_failed(self, mock_objects, mock_conductor_utils,
                                   mock_driver):
        cluster = mock.MagicMock()
        mock_objects.Cluster.get_by_uuid.return_value = cluster
        mock_cluster_driver = mock.MagicMock()
        mock_driver.Driver.get_driver.return_value = mock_cluster_driver
        mock_cluster_driver.delete_cluster.side_effect = FakeDriverException(
            'delete boom')

        self.assertRaises(FakeDriverException, self.handler.cluster_delete,
                          self.context, cluster.uuid)

        self.assertEqual(fields.ClusterStatus.DELETE_FAILED, cluster.status)
        self.assertEqual('delete boom', cluster.status_reason)
        cluster.save.assert_called_once()

    # cluster_resize

    @mock.patch.object(cluster_conductor, 'conductor_utils', autospec=True)
    @mock.patch.object(cluster_conductor, 'clients', autospec=True)
    def test_cluster_resize_invalid_status(self, mock_clients,
                                           mock_conductor_utils):
        cluster = mock.MagicMock()
        cluster.status = fields.ClusterStatus.DELETE_IN_PROGRESS
        nodegroup = mock.MagicMock()

        self.assertRaises(exception.NotSupported,
                          self.handler.cluster_resize,
                          self.context, cluster, 5, [], nodegroup)

        mock_conductor_utils.notify_about_cluster_operation.\
            assert_called_once_with(
                self.context, taxonomy.ACTION_UPDATE,
                taxonomy.OUTCOME_FAILURE, cluster)

    @mock.patch.object(cluster_conductor, 'driver', autospec=True)
    @mock.patch.object(cluster_conductor, 'scale_manager', autospec=True)
    @mock.patch.object(cluster_conductor, 'conductor_utils', autospec=True)
    @mock.patch.object(cluster_conductor, 'clients', autospec=True)
    def test_cluster_resize(self, mock_clients, mock_conductor_utils,
                            mock_scale_manager, mock_driver):
        cluster = mock.MagicMock()
        cluster.status = fields.ClusterStatus.CREATE_COMPLETE
        nodegroup = mock.MagicMock()
        nodegroup.node_count = 3
        ct = mock.MagicMock()
        mock_conductor_utils.retrieve_cluster_template.return_value = ct
        mock_cluster_driver = mock.MagicMock()
        mock_driver.Driver.get_driver.return_value = mock_cluster_driver

        result = self.handler.cluster_resize(
            self.context, cluster, 5, ['node-1'], nodegroup)

        mock_scale_manager.get_scale_manager.assert_called_once_with(
            self.context, mock_clients.OpenStackClients.return_value,
            cluster)
        self.assertEqual(5, nodegroup.node_count)
        nodegroup.save.assert_called_once()
        mock_cluster_driver.resize_cluster.assert_called_once_with(
            self.context, cluster,
            mock_scale_manager.get_scale_manager.return_value, 5,
            ['node-1'], nodegroup)
        self.assertEqual(fields.ClusterStatus.UPDATE_IN_PROGRESS,
                         cluster.status)
        self.assertIsNone(cluster.status_reason)
        cluster.save.assert_called_once()
        self.assertEqual(cluster, result)

    @mock.patch.object(cluster_conductor, 'driver', autospec=True)
    @mock.patch.object(cluster_conductor, 'scale_manager', autospec=True)
    @mock.patch.object(cluster_conductor, 'conductor_utils', autospec=True)
    @mock.patch.object(cluster_conductor, 'clients', autospec=True)
    def test_cluster_resize_failed(self, mock_clients, mock_conductor_utils,
                                   mock_scale_manager, mock_driver):
        cluster = mock.MagicMock()
        cluster.status = fields.ClusterStatus.CREATE_COMPLETE
        nodegroup = mock.MagicMock()
        nodegroup.node_count = 3
        mock_cluster_driver = mock.MagicMock()
        mock_driver.Driver.get_driver.return_value = mock_cluster_driver
        mock_cluster_driver.resize_cluster.side_effect = FakeDriverException(
            'resize boom')

        self.assertRaises(FakeDriverException, self.handler.cluster_resize,
                          self.context, cluster, 5, ['node-1'], nodegroup)

        self.assertEqual(fields.ClusterStatus.UPDATE_FAILED, cluster.status)
        self.assertEqual('resize boom', cluster.status_reason)
        cluster.save.assert_called_once()
        self.assertEqual(3, nodegroup.node_count)
        self.assertEqual(fields.ClusterStatus.UPDATE_FAILED,
                         nodegroup.status)
        self.assertEqual('resize boom', nodegroup.status_reason)
        # Once to set the new node_count, once more to restore the old one.
        self.assertEqual(2, nodegroup.save.call_count)

    # cluster_upgrade

    @mock.patch.object(cluster_conductor, 'conductor_utils', autospec=True)
    def test_cluster_upgrade_invalid_status(self, mock_conductor_utils):
        cluster = mock.MagicMock()
        cluster.status = fields.ClusterStatus.DELETE_IN_PROGRESS
        cluster_template = mock.MagicMock()
        nodegroup = mock.MagicMock()

        self.assertRaises(exception.NotSupported,
                          self.handler.cluster_upgrade,
                          self.context, cluster, cluster_template, 1,
                          nodegroup)

        mock_conductor_utils.notify_about_cluster_operation.\
            assert_called_once_with(
                self.context, taxonomy.ACTION_UPDATE,
                taxonomy.OUTCOME_FAILURE, cluster)

    @mock.patch.object(cluster_conductor, 'driver', autospec=True)
    @mock.patch.object(cluster_conductor, 'conductor_utils', autospec=True)
    def test_cluster_upgrade(self, mock_conductor_utils, mock_driver):
        cluster = mock.MagicMock()
        cluster.status = fields.ClusterStatus.CREATE_COMPLETE
        cluster_template = mock.MagicMock()
        nodegroup = mock.MagicMock()
        ct = mock.MagicMock()
        mock_conductor_utils.retrieve_cluster_template.return_value = ct
        mock_cluster_driver = mock.MagicMock()
        mock_driver.Driver.get_driver.return_value = mock_cluster_driver

        result = self.handler.cluster_upgrade(
            self.context, cluster, cluster_template, 1, nodegroup)

        mock_cluster_driver.upgrade_cluster.assert_called_once_with(
            self.context, cluster, cluster_template, 1, nodegroup, False)
        self.assertEqual(fields.ClusterStatus.UPDATE_IN_PROGRESS,
                         cluster.status)
        self.assertEqual(fields.ClusterStatus.UPDATE_IN_PROGRESS,
                         nodegroup.status)
        self.assertIsNone(cluster.status_reason)
        nodegroup.save.assert_called_once()
        cluster.save.assert_called_once()
        self.assertEqual(cluster, result)

    @mock.patch.object(cluster_conductor, 'driver', autospec=True)
    @mock.patch.object(cluster_conductor, 'conductor_utils', autospec=True)
    def test_cluster_upgrade_not_supported_by_driver(
            self, mock_conductor_utils, mock_driver):
        cluster = mock.MagicMock()
        cluster.status = fields.ClusterStatus.CREATE_COMPLETE
        original_status = cluster.status
        cluster_template = mock.MagicMock()
        nodegroup = mock.MagicMock()
        mock_cluster_driver = mock.MagicMock()
        mock_driver.Driver.get_driver.return_value = mock_cluster_driver
        mock_cluster_driver.upgrade_cluster.side_effect = (
            exception.NotSupported(operation='upgrade'))

        self.assertRaises(exception.NotSupported,
                          self.handler.cluster_upgrade,
                          self.context, cluster, cluster_template, 1,
                          nodegroup)

        # Status is left untouched when the driver itself doesn't
        # support the upgrade operation.
        self.assertEqual(original_status, cluster.status)
        cluster.save.assert_not_called()
        nodegroup.save.assert_not_called()

    @mock.patch.object(cluster_conductor, 'driver', autospec=True)
    @mock.patch.object(cluster_conductor, 'conductor_utils', autospec=True)
    def test_cluster_upgrade_failed(self, mock_conductor_utils, mock_driver):
        cluster = mock.MagicMock()
        cluster.status = fields.ClusterStatus.CREATE_COMPLETE
        cluster_template = mock.MagicMock()
        nodegroup = mock.MagicMock()
        mock_cluster_driver = mock.MagicMock()
        mock_driver.Driver.get_driver.return_value = mock_cluster_driver
        mock_cluster_driver.upgrade_cluster.side_effect = FakeDriverException(
            'upgrade boom')

        self.assertRaises(FakeDriverException, self.handler.cluster_upgrade,
                          self.context, cluster, cluster_template, 1,
                          nodegroup)

        self.assertEqual(fields.ClusterStatus.UPDATE_FAILED, cluster.status)
        self.assertEqual('upgrade boom', cluster.status_reason)
        cluster.save.assert_called_once()
        self.assertEqual(fields.ClusterStatus.UPDATE_FAILED,
                         nodegroup.status)
        self.assertEqual('upgrade boom', nodegroup.status_reason)
        nodegroup.save.assert_called_once()
