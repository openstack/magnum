# Copyright (c) 2018 NEC, Corp.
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

import runpy
from unittest import mock

from oslo_upgradecheck.upgradecheck import Code

from magnum.cmd import status
from magnum.tests import base


class TestUpgradeChecks(base.TestCase):

    def setUp(self):
        super(TestUpgradeChecks, self).setUp()
        self.cmd = status.Checks()

    def test_checks(self):
        for name, func in self.cmd._upgrade_checks:
            if isinstance(func, tuple):
                func_name, kwargs = func
                result = func_name(self, **kwargs)
            else:
                result = func(self)
            self.assertEqual(Code.SUCCESS, result.code)

    @mock.patch('oslo_upgradecheck.upgradecheck.main', autospec=True)
    def test_main(self, mock_ug_main):
        mock_ug_main.return_value = 0

        result = status.main()

        self.assertEqual(0, result)
        mock_ug_main.assert_called_once_with(
            status.CONF, project='magnum',
            upgrade_command=mock.ANY)
        self.assertIsInstance(
            mock_ug_main.call_args[1]['upgrade_command'], status.Checks)

    @mock.patch('sys.exit', autospec=True)
    @mock.patch('oslo_upgradecheck.upgradecheck.main', autospec=True)
    def test_main_as_script(self, mock_ug_main, mock_exit):
        mock_ug_main.return_value = 0

        runpy.run_module('magnum.cmd.status', run_name='__main__')

        mock_exit.assert_called_once_with(0)
