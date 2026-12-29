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

import importlib
from unittest import mock
import warnings

from oslo_service import backend

import magnum
from magnum.tests import base


class TestMagnumInit(base.TestCase):
    """Exercise the module level backend initialization in magnum/__init__.

    magnum/__init__.py selects the "threading" oslo_service backend as
    soon as the package is imported. If some other code has already
    selected a different backend, oslo_service raises
    BackendAlreadySelected, which magnum/__init__.py catches and turns
    into a warning. Reload the module with a conflicting backend already
    cached to exercise that except branch, then restore the original
    state so other tests are not affected.
    """

    def test_reinit_with_conflicting_backend_warns(self):
        original_type = backend._cached_backend_type
        original_backend = backend._cached_backend
        original_components = backend._cached_components

        backend._cached_backend_type = backend.BackendType.EVENTLET
        try:
            with mock.patch.object(
                    warnings, 'warn', autospec=True) as mock_warn:
                importlib.reload(magnum)

            mock_warn.assert_called_once_with(
                'The selected oslo_service backend is "eventlet"')
        finally:
            backend._cached_backend_type = original_type
            backend._cached_backend = original_backend
            backend._cached_components = original_components
            importlib.reload(magnum)
