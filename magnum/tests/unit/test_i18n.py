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

from magnum import i18n
from magnum.tests import base


class TestI18n(base.TestCase):

    @mock.patch('oslo_i18n.translate', autospec=True)
    def test_translate(self, mock_translate):
        mock_translate.return_value = 'translated value'

        result = i18n.translate('a message', 'en_US')

        mock_translate.assert_called_once_with('a message', 'en_US')
        self.assertEqual('translated value', result)

    @mock.patch('oslo_i18n.get_available_languages', autospec=True)
    def test_get_available_languages(self, mock_get_available_languages):
        mock_get_available_languages.return_value = ['en_US', 'fr_FR']

        result = i18n.get_available_languages()

        mock_get_available_languages.assert_called_once_with(i18n.DOMAIN)
        self.assertEqual(['en_US', 'fr_FR'], result)
