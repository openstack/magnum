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

from magnum.api.middleware import auth_token
from magnum.common import exception
from magnum.tests import base


class TestAuthTokenMiddleware(base.BaseTestCase):

    @mock.patch(
        'keystonemiddleware.auth_token.AuthProtocol.__init__', autospec=True)
    def test_init_with_no_public_api_routes(self, mock_super_init):
        mock_super_init.return_value = None

        middleware = auth_token.AuthTokenMiddleware(
            mock.sentinel.app, {}, public_api_routes=None)

        self.assertEqual([], middleware.public_api_routes)
        mock_super_init.assert_called_once_with(
            middleware, mock.sentinel.app, {})

    @mock.patch(
        'keystonemiddleware.auth_token.AuthProtocol.__init__', autospec=True)
    def test_init_with_invalid_route_raises_config_invalid(
            self, mock_super_init):
        mock_super_init.return_value = None

        self.assertRaises(
            exception.ConfigInvalid,
            auth_token.AuthTokenMiddleware,
            mock.sentinel.app, {}, public_api_routes=['('])

        self.assertFalse(mock_super_init.called)
