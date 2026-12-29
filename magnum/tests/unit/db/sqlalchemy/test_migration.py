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

"""Tests for the alembic-backed magnum.db.sqlalchemy.migration module."""

from unittest import mock

from magnum.db.sqlalchemy import migration
from magnum.tests import base


class SqlAlchemyMigrationTestCase(base.TestCase):

    @mock.patch(
        'magnum.db.sqlalchemy.migration.alembic_config.Config', autospec=True)
    def test_get_alembic_config(self, mock_config_cls):
        mock_cfg = mock.Mock()
        mock_config_cls.return_value = mock_cfg

        result = migration._get_alembic_config()

        mock_config_cls.assert_called_once()
        mock_cfg.set_main_option.assert_called_once()
        args, kwargs = mock_cfg.set_main_option.call_args
        self.assertEqual('script_location', args[0])
        self.assertTrue(args[1].endswith('alembic'))
        self.assertEqual(mock_cfg, result)

    @mock.patch(
        'magnum.db.sqlalchemy.migration.alembic_migration', autospec=True)
    @mock.patch.object(
        migration.enginefacade.writer, 'get_engine', autospec=True)
    def test_version(self, mock_get_engine, mock_alembic_migration):
        mock_conn = mock.MagicMock()
        mock_engine = mock.Mock()
        mock_engine.connect.return_value = mock_conn
        mock_get_engine.return_value = mock_engine

        mock_ctx = mock.Mock()
        mock_alembic_migration.MigrationContext.configure.return_value = (
            mock_ctx)
        mock_ctx.get_current_revision.return_value = 'some_revision'

        result = migration.version()

        mock_get_engine.assert_called_once_with()
        self.assertEqual('some_revision', result)

    @mock.patch(
        'magnum.db.sqlalchemy.migration._get_alembic_config', autospec=True)
    @mock.patch(
        'magnum.db.sqlalchemy.migration.alembic_command', autospec=True)
    def test_upgrade_with_version(self, mock_alembic_command,
                                  mock_get_config):
        mock_cfg = mock.Mock()
        mock_get_config.return_value = mock_cfg

        migration.upgrade('some_version')

        mock_alembic_command.upgrade.assert_called_once_with(
            mock_cfg, 'some_version')

    @mock.patch(
        'magnum.db.sqlalchemy.migration._get_alembic_config', autospec=True)
    @mock.patch(
        'magnum.db.sqlalchemy.migration.alembic_command', autospec=True)
    def test_upgrade_default_head(self, mock_alembic_command,
                                  mock_get_config):
        mock_cfg = mock.Mock()
        mock_get_config.return_value = mock_cfg

        migration.upgrade(None)

        mock_alembic_command.upgrade.assert_called_once_with(
            mock_cfg, 'head')

    @mock.patch(
        'magnum.db.sqlalchemy.migration._get_alembic_config', autospec=True)
    @mock.patch(
        'magnum.db.sqlalchemy.migration.alembic_command', autospec=True)
    def test_stamp(self, mock_alembic_command, mock_get_config):
        mock_cfg = mock.Mock()
        mock_get_config.return_value = mock_cfg

        migration.stamp('some_revision')

        mock_alembic_command.stamp.assert_called_once_with(
            mock_cfg, 'some_revision')

    @mock.patch(
        'magnum.db.sqlalchemy.migration._get_alembic_config', autospec=True)
    @mock.patch(
        'magnum.db.sqlalchemy.migration.alembic_command', autospec=True)
    def test_revision(self, mock_alembic_command, mock_get_config):
        mock_cfg = mock.Mock()
        mock_get_config.return_value = mock_cfg
        mock_alembic_command.revision.return_value = 'revision_result'

        result = migration.revision('a message', True)

        mock_alembic_command.revision.assert_called_once_with(
            mock_cfg, message='a message', autogenerate=True)
        self.assertEqual('revision_result', result)

    @mock.patch(
        'magnum.db.sqlalchemy.migration._get_alembic_config', autospec=True)
    @mock.patch(
        'magnum.db.sqlalchemy.migration.alembic_command', autospec=True)
    def test_revision_defaults(self, mock_alembic_command, mock_get_config):
        mock_cfg = mock.Mock()
        mock_get_config.return_value = mock_cfg

        migration.revision()

        mock_alembic_command.revision.assert_called_once_with(
            mock_cfg, message=None, autogenerate=False)
