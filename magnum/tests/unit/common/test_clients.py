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

from openstack import connection as sdk_connection
from unittest import mock

from magnum.common import clients
from magnum.common import exception
import magnum.conf
from magnum.tests import base

CONF = magnum.conf.CONF


class ClientsTest(base.BaseTestCase):

    def setUp(self):
        super(ClientsTest, self).setUp()

    @mock.patch.object(clients.OpenStackClients, 'keystone', autospec=True)
    def test_url_for(self, mock_keystone):
        obj = clients.OpenStackClients(None)
        obj.url_for(service_type='fake_service', interface='fake_endpoint')

        mock_endpoint = mock_keystone.return_value.session.get_endpoint
        mock_endpoint.assert_called_once_with(service_type='fake_service',
                                              interface='fake_endpoint')

    @mock.patch.object(clients.OpenStackClients, 'keystone', autospec=True)
    def test_magnum_url(self, mock_keystone):
        fake_region = 'fake_region'
        fake_endpoint = 'fake_endpoint'
        CONF.set_override('region_name', fake_region,
                          group='magnum_client')
        CONF.set_override('endpoint_type', fake_endpoint,
                          group='magnum_client')
        obj = clients.OpenStackClients(None)
        obj.magnum_url()

        mock_endpoint = mock_keystone.return_value.session.get_endpoint
        mock_endpoint.assert_called_once_with(region_name=fake_region,
                                              service_type='container-infra',
                                              interface=fake_endpoint)

    @mock.patch.object(clients.OpenStackClients, 'keystone', autospec=True)
    @mock.patch.object(sdk_connection, 'Connection', autospec=True)
    @mock.patch.object(clients.OpenStackClients, 'url_for', autospec=True)
    def _test_clients_glance(self, expected_region_name, mock_url,
                             mock_conn, mock_keystone):
        con = mock.MagicMock()
        con.auth_url = "keystone_url"
        mock_url.return_value = "url_from_keystone"
        keystone = mock.MagicMock()
        keystone.session = mock.MagicMock()
        mock_keystone.return_value = keystone
        obj = clients.OpenStackClients(con)
        obj._glance = None
        obj.glance()
        mock_conn.assert_called_once_with(
            session=keystone.session,
            **{'image_endpoint_override': 'url_from_keystone'})

        mock_keystone.assert_called_once_with(obj)
        mock_url.assert_called_once_with(obj, service_type='image',
                                         interface='publicURL',
                                         region_name=expected_region_name)

    def test_clients_glance(self):
        self._test_clients_glance(None)

    def test_clients_glance_region(self):
        CONF.set_override('region_name', 'myregion', group='glance_client')
        self._test_clients_glance('myregion')

    def test_clients_glance_noauth(self):
        con = mock.MagicMock()
        con.auth_token = None
        con.auth_token_info = None
        auth_url = mock.PropertyMock(name="auth_url",
                                     return_value="keystone_url")
        type(con).auth_url = auth_url
        con.get_url_for = mock.Mock(name="get_url_for")
        con.get_url_for.return_value = "url_from_keystone"
        obj = clients.OpenStackClients(con)
        obj._glance = None
        self.assertRaises(exception.AuthorizationFailure, obj.glance)

    @mock.patch.object(clients.OpenStackClients, 'keystone', autospec=True)
    @mock.patch.object(sdk_connection, 'Connection', autospec=True)
    @mock.patch.object(clients.OpenStackClients, 'url_for', autospec=True)
    def test_clients_glance_cached(self, mock_url, mock_conn, mock_keystone):
        con = mock.MagicMock()
        con.auth_url = "keystone_url"
        mock_url.return_value = "url_from_keystone"
        keystone = mock.MagicMock()
        keystone.session = mock.MagicMock()
        mock_keystone.return_value = keystone
        obj = clients.OpenStackClients(con)
        obj._glance = None
        glance = obj.glance()
        glance_cached = obj.glance()
        self.assertEqual(glance, glance_cached)
        mock_conn.assert_called_once_with(
            session=keystone.session,
            **{'image_endpoint_override': 'url_from_keystone'})

    @mock.patch.object(clients.OpenStackClients, 'keystone', autospec=True)
    @mock.patch.object(sdk_connection, 'Connection', autospec=True)
    @mock.patch.object(clients.OpenStackClients, 'url_for', autospec=True)
    def _test_clients_barbican(self, expected_region_name, mock_url,
                               mock_conn, mock_keystone):
        con = mock.MagicMock()
        con.auth_url = "keystone_url"
        mock_url.return_value = "url_from_keystone"
        keystone = mock.MagicMock()
        keystone.session = mock.MagicMock()
        mock_keystone.return_value = keystone
        obj = clients.OpenStackClients(con)
        obj._barbican = None
        obj.barbican()
        mock_conn.assert_called_once_with(
            session=keystone.session,
            **{'key_manager_endpoint_override': 'url_from_keystone'})

        mock_keystone.assert_called_once_with(obj)
        mock_url.assert_called_once_with(obj, service_type='key-manager',
                                         interface='publicURL',
                                         region_name=expected_region_name)

    def test_clients_barbican(self):
        self._test_clients_barbican(None)

    def test_clients_barbican_region(self):
        CONF.set_override('region_name', 'myregion',
                          group='barbican_client')
        self._test_clients_barbican('myregion')

    def test_clients_barbican_noauth(self):
        con = mock.MagicMock()
        con.auth_token = None
        con.auth_token_info = None
        auth_url = mock.PropertyMock(name="auth_url",
                                     return_value="keystone_url")
        type(con).auth_url = auth_url
        con.get_url_for = mock.Mock(name="get_url_for")
        con.get_url_for.return_value = "url_from_keystone"
        obj = clients.OpenStackClients(con)
        obj._barbican = None
        self.assertRaises(exception.AuthorizationFailure, obj.barbican)

    @mock.patch.object(clients.OpenStackClients, 'keystone', autospec=True)
    @mock.patch.object(sdk_connection, 'Connection', autospec=True)
    @mock.patch.object(clients.OpenStackClients, 'url_for', autospec=True)
    def test_clients_barbican_cached(self, mock_url, mock_conn, mock_keystone):
        con = mock.MagicMock()
        con.auth_url = "keystone_url"
        mock_url.return_value = "url_from_keystone"
        keystone = mock.MagicMock()
        keystone.session = mock.MagicMock()
        mock_keystone.return_value = keystone
        obj = clients.OpenStackClients(con)
        obj._barbican = None
        barbican = obj.barbican()
        barbican_cached = obj.barbican()
        self.assertEqual(barbican, barbican_cached)
        mock_conn.assert_called_once_with(
            session=keystone.session,
            **{'key_manager_endpoint_override': 'url_from_keystone'})

    @mock.patch.object(clients.OpenStackClients, 'keystone', autospec=True)
    @mock.patch.object(sdk_connection, 'Connection', autospec=True)
    @mock.patch.object(clients.OpenStackClients, 'url_for', autospec=True)
    def _test_clients_nova(self, expected_region_name, mock_url,
                           mock_conn, mock_keystone):
        con = mock.MagicMock()
        con.auth_url = "keystone_url"
        mock_url.return_value = "url_from_keystone"
        keystone = mock.MagicMock()
        keystone.session = mock.MagicMock()
        mock_keystone.return_value = keystone
        obj = clients.OpenStackClients(con)
        obj._nova = None
        obj.nova()
        mock_conn.assert_called_once_with(
            session=keystone.session,
            **{'compute_endpoint_override': 'url_from_keystone'})

        mock_keystone.assert_called_once_with(obj)
        mock_url.assert_called_once_with(obj, service_type='compute',
                                         interface='publicURL',
                                         region_name=expected_region_name)

    def test_clients_nova(self):
        self._test_clients_nova(None)

    def test_clients_nova_region(self):
        CONF.set_override('region_name', 'myregion', group='nova_client')
        self._test_clients_nova('myregion')

    def test_clients_nova_noauth(self):
        con = mock.MagicMock()
        con.auth_token = None
        con.auth_token_info = None
        con.get_url_for = mock.Mock(name="get_url_for")
        con.get_url_for.return_value = "url_from_keystone"
        obj = clients.OpenStackClients(con)
        obj._nova = None
        self.assertRaises(exception.AuthorizationFailure, obj.nova)

    @mock.patch.object(clients.OpenStackClients, 'keystone', autospec=True)
    @mock.patch.object(sdk_connection, 'Connection', autospec=True)
    @mock.patch.object(clients.OpenStackClients, 'url_for', autospec=True)
    def test_clients_nova_cached(self, mock_url, mock_conn, mock_keystone):
        con = mock.MagicMock()
        con.auth_url = "keystone_url"
        mock_url.return_value = "url_from_keystone"
        keystone = mock.MagicMock()
        keystone.session = mock.MagicMock()
        mock_keystone.return_value = keystone
        obj = clients.OpenStackClients(con)
        obj._nova = None
        nova = obj.nova()
        nova_cached = obj.nova()
        self.assertEqual(nova, nova_cached)
        mock_conn.assert_called_once_with(
            session=keystone.session,
            **{'compute_endpoint_override': 'url_from_keystone'})

    @mock.patch.object(clients.OpenStackClients, 'keystone', autospec=True)
    @mock.patch.object(sdk_connection, 'Connection', autospec=True)
    @mock.patch.object(clients.OpenStackClients, 'url_for', autospec=True)
    def _test_clients_neutron(self, expected_region_name, mock_url,
                              mock_conn, mock_keystone):
        fake_endpoint_type = 'fake_endpoint_type'
        CONF.set_override('endpoint_type', fake_endpoint_type,
                          group='neutron_client')
        con = mock.MagicMock()
        con.auth_url = "keystone_url"
        mock_url.return_value = "url_from_keystone"
        keystone = mock.MagicMock()
        keystone.session = mock.MagicMock()
        mock_keystone.return_value = keystone
        obj = clients.OpenStackClients(con)
        obj._neutron = None
        obj.neutron()
        mock_conn.assert_called_once_with(
            session=keystone.session,
            **{'network_endpoint_override': 'url_from_keystone'})

        mock_keystone.assert_called_once_with(obj)
        mock_url.assert_called_once_with(obj, service_type='network',
                                         interface=fake_endpoint_type,
                                         region_name=expected_region_name)

    def test_clients_neutron(self):
        self._test_clients_neutron(None)

    def test_clients_neutron_region(self):
        CONF.set_override('region_name', 'myregion',
                          group='neutron_client')
        self._test_clients_neutron('myregion')

    def test_clients_neutron_noauth(self):
        con = mock.MagicMock()
        con.auth_token = None
        con.auth_token_info = None
        con.get_url_for = mock.Mock(name="get_url_for")
        con.get_url_for.return_value = "url_from_keystone"
        obj = clients.OpenStackClients(con)
        obj._neutron = None
        self.assertRaises(exception.AuthorizationFailure, obj.neutron)

    @mock.patch.object(clients.OpenStackClients, 'keystone', autospec=True)
    @mock.patch.object(sdk_connection, 'Connection', autospec=True)
    @mock.patch.object(clients.OpenStackClients, 'url_for', autospec=True)
    def test_clients_neutron_cached(self, mock_url, mock_conn, mock_keystone):
        con = mock.MagicMock()
        con.auth_url = "keystone_url"
        mock_url.return_value = "url_from_keystone"
        keystone = mock.MagicMock()
        keystone.session = mock.MagicMock()
        mock_keystone.return_value = keystone
        obj = clients.OpenStackClients(con)
        obj._neutron = None
        neutron = obj.neutron()
        neutron_cached = obj.neutron()
        self.assertEqual(neutron, neutron_cached)
        mock_conn.assert_called_once_with(
            session=keystone.session,
            **{'network_endpoint_override': 'url_from_keystone'})

    @mock.patch.object(clients.OpenStackClients, 'keystone', autospec=True)
    @mock.patch.object(sdk_connection, 'Connection', autospec=True)
    @mock.patch.object(clients.OpenStackClients, 'url_for', autospec=True)
    def test_clients_octavia_cached(self, mock_url, mock_conn, mock_keystone):
        con = mock.MagicMock()
        con.auth_url = "keystone_url"
        mock_url.return_value = "url_from_keystone"
        keystone = mock.MagicMock()
        keystone.session = mock.MagicMock()
        mock_keystone.return_value = keystone
        obj = clients.OpenStackClients(con)
        obj._octavia = None
        octavia = obj.octavia()
        octavia_cached = obj.octavia()
        self.assertEqual(octavia, octavia_cached)
        mock_conn.assert_called_once_with(
            session=keystone.session,
            **{'load_balancer_endpoint_override': 'url_from_keystone'})
