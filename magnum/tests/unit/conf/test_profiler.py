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

from magnum.conf import profiler
from magnum.tests import base


class TestProfilerConf(base.TestCase):

    def test_register_opts_with_osprofiler_available(self):
        conf = mock.Mock()

        with mock.patch.object(
                profiler, 'profiler_opts', autospec=True) as mock_opts:
            profiler.register_opts(conf)

        mock_opts.set_defaults.assert_called_once_with(conf)

    def test_register_opts_without_osprofiler(self):
        conf = mock.Mock()

        with mock.patch.object(profiler, 'profiler_opts', None):
            # Should simply return without error, and without trying to
            # call set_defaults on a None object.
            self.assertIsNone(profiler.register_opts(conf))

    def test_list_opts(self):
        result = profiler.list_opts()

        self.assertEqual(
            {profiler.profiler_opts._profiler_opt_group:
             profiler.profiler_opts._PROFILER_OPTS},
            result)
