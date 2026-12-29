# Copyright 2010 United States Government as represented by the
# Administrator of the National Aeronautics and Space Administration.
# All Rights Reserved.
#
#    Licensed under the Apache License, Version 2.0 (the "License"); you may
#    not use this file except in compliance with the License. You may obtain
#    a copy of the License at
#
#         http://www.apache.org/licenses/LICENSE-2.0
#
#    Unless required by applicable law or agreed to in writing, software
#    distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
#    WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
#    License for the specific language governing permissions and limitations
#    under the License.

"""Tests for the top-level magnum.db.migration dispatch module."""

from unittest import mock

from magnum.db import migration
from magnum.tests import base


class MigrationTestCase(base.TestCase):

    def setUp(self):
        super(MigrationTestCase, self).setUp()
        # Ensure a clean slate for the module-level backend cache so
        # tests don't leak state between each other.
        migration._IMPL = None
        self.addCleanup(self._reset_impl)

    def _reset_impl(self):
        migration._IMPL = None

    @mock.patch('magnum.db.migration.driver.DriverManager', autospec=True)
    def test_get_backend_loads_driver(self, mock_driver_manager):
        mock_driver = mock.Mock()
        mock_driver_manager.return_value.driver = mock_driver

        result = migration.get_backend()

        mock_driver_manager.assert_called_once_with(
            "magnum.database.migration_backend",
            migration.CONF.database.backend)
        self.assertEqual(mock_driver, result)

    @mock.patch('magnum.db.migration.driver.DriverManager', autospec=True)
    def test_get_backend_caches_driver(self, mock_driver_manager):
        mock_driver = mock.Mock()
        mock_driver_manager.return_value.driver = mock_driver

        first = migration.get_backend()
        second = migration.get_backend()

        # DriverManager should only be instantiated once; the second
        # call must reuse the cached _IMPL value.
        mock_driver_manager.assert_called_once_with(
            "magnum.database.migration_backend",
            migration.CONF.database.backend)
        self.assertEqual(mock_driver, first)
        self.assertEqual(mock_driver, second)

    @mock.patch('magnum.db.migration.get_backend', autospec=True)
    def test_upgrade(self, mock_get_backend):
        mock_backend = mock.Mock()
        mock_get_backend.return_value = mock_backend

        result = migration.upgrade('some_version')

        mock_backend.upgrade.assert_called_once_with('some_version')
        self.assertEqual(mock_backend.upgrade.return_value, result)

    @mock.patch('magnum.db.migration.get_backend', autospec=True)
    def test_upgrade_default_version(self, mock_get_backend):
        mock_backend = mock.Mock()
        mock_get_backend.return_value = mock_backend

        migration.upgrade()

        mock_backend.upgrade.assert_called_once_with(None)

    @mock.patch('magnum.db.migration.get_backend', autospec=True)
    def test_version(self, mock_get_backend):
        mock_backend = mock.Mock()
        mock_get_backend.return_value = mock_backend

        result = migration.version()

        mock_backend.version.assert_called_once_with()
        self.assertEqual(mock_backend.version.return_value, result)

    @mock.patch('magnum.db.migration.get_backend', autospec=True)
    def test_stamp(self, mock_get_backend):
        mock_backend = mock.Mock()
        mock_get_backend.return_value = mock_backend

        result = migration.stamp('some_version')

        mock_backend.stamp.assert_called_once_with('some_version')
        self.assertEqual(mock_backend.stamp.return_value, result)

    @mock.patch('magnum.db.migration.get_backend', autospec=True)
    def test_revision(self, mock_get_backend):
        mock_backend = mock.Mock()
        mock_get_backend.return_value = mock_backend

        result = migration.revision('a message', True)

        mock_backend.revision.assert_called_once_with('a message', True)
        self.assertEqual(mock_backend.revision.return_value, result)
