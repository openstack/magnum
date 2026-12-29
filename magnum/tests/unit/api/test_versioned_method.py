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

from magnum.api import versioned_method
from magnum.tests import base


class TestVersionedMethod(base.TestCase):

    def test_init(self):
        def func():
            pass

        method = versioned_method.VersionedMethod('foo', '1.0', '1.5', func)

        self.assertEqual('foo', method.name)
        self.assertEqual('1.0', method.start_version)
        self.assertEqual('1.5', method.end_version)
        self.assertEqual(func, method.func)

    def test_str(self):
        def func():
            pass

        method = versioned_method.VersionedMethod('foo', '1.0', '1.5', func)

        self.assertEqual(
            'Version Method foo: min: 1.0, max: 1.5', str(method))
