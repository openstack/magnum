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

from oslo_config import fixture

from keystoneauth1 import identity as ka_identity
from keystonemiddleware import opts as km_opts
from openstack import exceptions as sdk_exceptions

from magnum.common import exception
from magnum.common import keystone
import magnum.conf
from magnum.conf import keystone as ksconf
from magnum.tests import base
from magnum.tests import utils

CONF = magnum.conf.CONF


@mock.patch('magnum.common.keystone.sdk_connection.Connection', autospec=True)
class KeystoneClientTest(base.TestCase):

    def setUp(self):
        super(KeystoneClientTest, self).setUp()
        dummy_url = 'http://server.test:5000/v3'

        self.ctx = utils.dummy_context()
        self.ctx.auth_url = dummy_url
        self.ctx.auth_token = 'abcd1234'

        plugin = keystone.ka_loading.get_plugin_loader('password')
        opts = keystone.ka_loading.get_auth_plugin_conf_options(plugin)
        cfg_fixture = self.useFixture(fixture.Config())
        cfg_fixture.register_opts(opts, group=ksconf.CFG_GROUP)
        self.config(auth_type='password',
                    auth_url=dummy_url,
                    username='fake_user',
                    password='fake_pass',
                    project_name='fake_project',
                    group=ksconf.CFG_GROUP)

    def test_client_with_password(self, mock_conn):
        self.ctx.is_admin = True
        self.ctx.auth_token_info = None
        self.ctx.auth_token = None
        ks_client = keystone.KeystoneClientV3(self.ctx)
        ks_client.client
        session = ks_client.session
        auth_plugin = session.auth
        mock_conn.assert_called_once_with(session=session)
        self.assertIsInstance(auth_plugin, ka_identity.Password)

    @mock.patch('magnum.common.keystone.ka_access', autospec=True)
    def test_client_with_access_info(self, mock_access, mock_conn):
        self.ctx.auth_token_info = mock.MagicMock()
        ks_client = keystone.KeystoneClientV3(self.ctx)
        ks_client.client
        session = ks_client.session
        auth_plugin = session.auth
        mock_access.create.assert_called_once_with(body=mock.ANY,
                                                   auth_token='abcd1234')
        mock_conn.assert_called_once_with(session=session)
        self.assertIsInstance(auth_plugin, ka_identity.access.AccessInfoPlugin)

    @mock.patch('magnum.common.keystone.ka_v3', autospec=True)
    def test_client_with_token(self, mock_v3, mock_conn):
        ks_client = keystone.KeystoneClientV3(self.ctx)
        ks_client.client
        session = ks_client.session
        mock_v3.Token.assert_called_once_with(
            auth_url='http://server.test:5000/v3', token='abcd1234')
        mock_conn.assert_called_once_with(session=session)

    def test_client_with_no_credentials(self, mock_conn):
        self.ctx.auth_token = None
        ks_client = keystone.KeystoneClientV3(self.ctx)
        self.assertRaises(exception.AuthorizationFailure,
                          ks_client._get_auth)
        mock_conn.assert_not_called()

    def test_get_validate_region_name(self, mock_conn):
        key = 'region_name'
        val = 'RegionOne'
        CONF.set_override(key, val, 'cinder_client')
        mock_region = mock.MagicMock()
        mock_region.id = 'RegionOne'
        mock_conn.return_value.identity.regions.return_value = [mock_region]
        ks_client = keystone.KeystoneClientV3(self.ctx)
        region_name = ks_client.get_validate_region_name(val)
        self.assertEqual('RegionOne', region_name)

    def test_get_validate_region_name_not_found(self, mock_conn):
        key = 'region_name'
        val = 'region123'
        CONF.set_override(key, val, 'cinder_client')
        ks_client = keystone.KeystoneClientV3(self.ctx)
        self.assertRaises(exception.InvalidParameterValue,
                          ks_client.get_validate_region_name, val)

    def test_get_validate_region_name_is_None(self, mock_conn):
        key = 'region_name'
        val = None
        CONF.set_override(key, val, 'cinder_client')
        ks_client = keystone.KeystoneClientV3(self.ctx)
        self.assertRaises(exception.InvalidParameterValue,
                          ks_client.get_validate_region_name, val)

    def test_get_validate_region_name_not_found_exception(self, mock_conn):
        key = 'region_name'
        val = 'RegionOne'
        CONF.set_override(key, val, 'cinder_client')
        mock_conn.return_value.identity.regions.side_effect = (
            sdk_exceptions.NotFoundException('not found'))
        ks_client = keystone.KeystoneClientV3(self.ctx)
        self.assertRaises(exception.InvalidParameterValue,
                          ks_client.get_validate_region_name, val)

    def test_get_validate_region_name_list_failed(self, mock_conn):
        key = 'region_name'
        val = 'RegionOne'
        CONF.set_override(key, val, 'cinder_client')
        mock_conn.return_value.identity.regions.side_effect = Exception(
            'boom')
        ks_client = keystone.KeystoneClientV3(self.ctx)
        self.assertRaises(exception.RegionsListFailed,
                          ks_client.get_validate_region_name, val)

    def test_auth_token(self, mock_conn):
        ks_client = keystone.KeystoneClientV3(self.ctx)
        ks_client._session = mock.MagicMock()
        ks_client._session.get_token.return_value = 'fake_token'
        self.assertEqual('fake_token', ks_client.auth_token)
        ks_client._session.get_token.assert_called_once_with()

    def test_client_cached(self, mock_conn):
        ks_client = keystone.KeystoneClientV3(self.ctx)
        first_client = ks_client.client
        second_client = ks_client.client
        self.assertIs(first_client, second_client)
        mock_conn.assert_called_once_with(session=ks_client.session)

    def test_auth_url_fallback_to_legacy_group(self, mock_conn):
        for group, opts in km_opts.list_auth_token_opts():
            CONF.register_opts(opts, group=group)
        legacy_url = 'http://legacy.test:5000/v3'
        self.config(www_authenticate_uri=legacy_url,
                    group=ksconf.CFG_LEGACY_GROUP)
        self.config(auth_url=None, group=ksconf.CFG_GROUP)
        ks_client = keystone.KeystoneClientV3(self.ctx)
        self.assertEqual(legacy_url, ks_client.auth_url)


class IsOctaviaEnabledTest(base.TestCase):

    @mock.patch('magnum.common.keystone.KeystoneClientV3', autospec=True)
    @mock.patch('magnum.common.context.make_admin_context', autospec=True)
    def test_is_octavia_enabled_true(self, mock_admin_ctx, mock_ks_client):
        mock_service = mock.MagicMock()
        mock_service.is_enabled = True
        mock_ks_client.return_value.client.services.return_value = [
            mock_service]
        self.assertTrue(keystone.is_octavia_enabled())

    @mock.patch('magnum.common.keystone.KeystoneClientV3', autospec=True)
    @mock.patch('magnum.common.context.make_admin_context', autospec=True)
    def test_is_octavia_enabled_false_when_disabled(self, mock_admin_ctx,
                                                    mock_ks_client):
        mock_service = mock.MagicMock()
        mock_service.is_enabled = False
        mock_ks_client.return_value.client.services.return_value = [
            mock_service]
        self.assertFalse(keystone.is_octavia_enabled())

    @mock.patch('magnum.common.keystone.KeystoneClientV3', autospec=True)
    @mock.patch('magnum.common.context.make_admin_context', autospec=True)
    def test_is_octavia_enabled_false_when_no_services(self, mock_admin_ctx,
                                                       mock_ks_client):
        mock_ks_client.return_value.client.services.return_value = []
        self.assertFalse(keystone.is_octavia_enabled())

    @mock.patch('magnum.common.keystone.KeystoneClientV3', autospec=True)
    @mock.patch('magnum.common.context.make_admin_context', autospec=True)
    def test_is_octavia_enabled_services_list_failed(self, mock_admin_ctx,
                                                     mock_ks_client):
        mock_ks_client.return_value.client.services.side_effect = Exception(
            'boom')
        self.assertRaises(exception.ServicesListFailed,
                          keystone.is_octavia_enabled)
