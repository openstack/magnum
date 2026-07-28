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

from openstack import exceptions as sdk_exceptions

from magnum.common import nova
from magnum.tests import base


class NovaTest(base.TestCase):

    @mock.patch('magnum.common.clients.OpenStackClients', autospec=True)
    def test_get_ssh_key(self, mock_clients):
        fake_keypair_ident = "fake_keypair"
        mock_nclient = mock.MagicMock()
        mock_keypair = mock.MagicMock()
        mock_keypair.public_key = "fake_public_key\n"
        mock_nclient.get_keypair.return_value = mock_keypair

        osc = mock.MagicMock()
        mock_clients.return_value = osc
        osc.nova.return_value = mock_nclient

        public_key = nova.get_ssh_key(self.context, fake_keypair_ident)

        mock_nclient.get_keypair.assert_called_once_with(fake_keypair_ident)
        self.assertEqual("fake_public_key", public_key)

    @mock.patch('magnum.common.clients.OpenStackClients', autospec=True)
    def test_get_ssh_key_not_found(self, mock_clients):
        fake_keypair_ident = "fake_keypair"
        mock_nclient = mock.MagicMock()
        mock_nclient.get_keypair.side_effect = (
            sdk_exceptions.ResourceNotFound())

        osc = mock.MagicMock()
        mock_clients.return_value = osc
        osc.nova.return_value = mock_nclient

        public_key = nova.get_ssh_key(self.context, fake_keypair_ident)

        self.assertEqual("", public_key)
