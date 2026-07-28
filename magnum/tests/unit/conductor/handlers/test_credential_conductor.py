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

from magnum.common import exception
from magnum.conductor.handlers import credential_conductor
from magnum.objects import fields
from magnum.tests import base


class TestCredentialConductor(base.TestCase):
    def setUp(self):
        super(TestCredentialConductor, self).setUp()
        self.handler = credential_conductor.Handler()

    @mock.patch(
        'magnum.drivers.common.driver.Driver.get_driver_for_cluster',
        autospec=True)
    def test_credential_rotate(self, mock_get_driver):
        mock_cluster = mock.MagicMock()
        mock_cluster.status = fields.ClusterStatus.CREATE_COMPLETE
        mock_cluster_driver = mock.MagicMock()
        mock_get_driver.return_value = mock_cluster_driver

        self.handler.credential_rotate(self.context, mock_cluster)

        mock_get_driver.assert_called_once_with(self.context, mock_cluster)
        mock_cluster_driver.rotate_credential.assert_called_once_with(
            self.context, mock_cluster)

    def test_credential_rotate_not_allowed_status(self):
        mock_cluster = mock.MagicMock()
        mock_cluster.status = fields.ClusterStatus.DELETE_COMPLETE

        self.assertRaises(
            exception.NotSupported,
            self.handler.credential_rotate,
            self.context, mock_cluster)

    @mock.patch(
        'magnum.drivers.common.driver.Driver.get_driver_for_cluster',
        autospec=True)
    def test_credential_rotate_driver_not_implemented(self, mock_get_driver):
        mock_cluster = mock.MagicMock()
        mock_cluster.status = fields.ClusterStatus.CREATE_COMPLETE
        mock_cluster_driver = mock.MagicMock()
        mock_cluster_driver.rotate_credential.side_effect = (
            NotImplementedError())
        mock_get_driver.return_value = mock_cluster_driver

        self.assertRaises(
            exception.NotSupported,
            self.handler.credential_rotate,
            self.context, mock_cluster)
