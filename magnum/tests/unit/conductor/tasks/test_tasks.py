# Copyright 2015 NEC Corporation.  All rights reserved.
#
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

from magnum.conductor import tasks
from magnum.tests import base


class FakeOSTask(tasks.OSBaseTask):
    """Concrete OSBaseTask subclass for testing.

    taskflow.task.Task.execute is abstract, so OSBaseTask cannot be
    instantiated directly.
    """

    def execute(self, *args, **kwargs):
        pass


class TestOSBaseTask(base.TestCase):

    def test_init_sets_os_client_and_name(self):
        os_client = mock.Mock()

        task = FakeOSTask(os_client, name='my-task')

        self.assertEqual(os_client, task.os_client)
        self.assertEqual('my-task', task.name)

    def test_init_defaults_name(self):
        os_client = mock.Mock()

        task = FakeOSTask(os_client)

        # taskflow.task.Task derives a default name from the class path
        # when none is supplied.
        self.assertIsNotNone(task.name)
        self.assertEqual(os_client, task.os_client)
