# Copyright 2019 Catalyst Cloud Ltd.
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

from magnum.common import cinder
from magnum.common import exception
from magnum.tests import base


class CinderTest(base.TestCase):

    @mock.patch('magnum.common.clients.OpenStackClients', autospec=True)
    def test_get_default_docker_volume_type_from_conf(self, mock_clients):
        self.config(default_docker_volume_type='fake_type', group='cinder')

        volume_type = cinder.get_default_docker_volume_type(self.context)

        self.assertEqual('fake_type', volume_type)
        self.assertFalse(mock_clients.called)

    @mock.patch('magnum.common.clients.OpenStackClients', autospec=True)
    def test_get_default_docker_volume_type_random(self, mock_clients):
        self.config(default_docker_volume_type=None, group='cinder')
        mock_cclient = mock.MagicMock()
        mock_type = mock.MagicMock()
        mock_type.name = 'random_type'
        mock_cclient.types.return_value = [mock_type]

        osc = mock.MagicMock()
        mock_clients.return_value = osc
        osc.cinder.return_value = mock_cclient

        volume_type = cinder.get_default_docker_volume_type(self.context)

        self.assertEqual('random_type', volume_type)

    @mock.patch('magnum.common.clients.OpenStackClients', autospec=True)
    def test_get_default_boot_volume_type_from_conf(self, mock_clients):
        self.config(default_boot_volume_type='fake_type', group='cinder')

        volume_type = cinder.get_default_boot_volume_type(self.context)

        self.assertEqual('fake_type', volume_type)
        self.assertFalse(mock_clients.called)

    @mock.patch('magnum.common.clients.OpenStackClients', autospec=True)
    def test_get_default_boot_volume_type_random(self, mock_clients):
        self.config(default_boot_volume_type=None, group='cinder')
        mock_cclient = mock.MagicMock()
        mock_type = mock.MagicMock()
        mock_type.name = 'random_type'
        mock_cclient.types.return_value = [mock_type]

        osc = mock.MagicMock()
        mock_clients.return_value = osc
        osc.cinder.return_value = mock_cclient

        volume_type = cinder.get_default_boot_volume_type(self.context)

        self.assertEqual('random_type', volume_type)

    @mock.patch('magnum.common.clients.OpenStackClients', autospec=True)
    def test_get_default_etcd_volume_type_from_conf(self, mock_clients):
        self.config(default_etcd_volume_type='fake_type', group='cinder')

        volume_type = cinder.get_default_etcd_volume_type(self.context)

        self.assertEqual('fake_type', volume_type)
        self.assertFalse(mock_clients.called)

    @mock.patch('magnum.common.clients.OpenStackClients', autospec=True)
    def test_get_default_etcd_volume_type_random(self, mock_clients):
        self.config(default_etcd_volume_type=None, group='cinder')
        mock_cclient = mock.MagicMock()
        mock_type = mock.MagicMock()
        mock_type.name = 'random_type'
        mock_cclient.types.return_value = [mock_type]

        osc = mock.MagicMock()
        mock_clients.return_value = osc
        osc.cinder.return_value = mock_cclient

        volume_type = cinder.get_default_etcd_volume_type(self.context)

        self.assertEqual('random_type', volume_type)

    @mock.patch('magnum.common.clients.OpenStackClients', autospec=True)
    def test_get_random_volume_type_not_found(self, mock_clients):
        self.config(default_docker_volume_type=None, group='cinder')
        mock_cclient = mock.MagicMock()
        mock_cclient.types.return_value = []

        osc = mock.MagicMock()
        mock_clients.return_value = osc
        osc.cinder.return_value = mock_cclient

        self.assertRaises(
            exception.VolumeTypeNotFound,
            cinder.get_default_docker_volume_type,
            self.context
        )
