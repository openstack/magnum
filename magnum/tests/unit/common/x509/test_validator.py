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

import unittest

from cryptography import x509 as c_x509

from magnum.common.exception import CertificateValidationError
from magnum.common.x509 import validator as v
import magnum.conf

CONF = magnum.conf.CONF


class TestValidators(unittest.TestCase):
    def setUp(self):
        super(TestValidators, self).setUp()
        self.addCleanup(CONF.clear_override, 'allow_ca', group='x509')
        self.addCleanup(CONF.clear_override, 'allowed_extensions',
                        group='x509')
        self.addCleanup(CONF.clear_override, 'allowed_key_usage',
                        group='x509')

    def _build_key_usage(self, critical=False):
        # Digital Signature and Key Encipherment are enabled
        key_usage = c_x509.KeyUsage(
            True, False, True, False, False, False, False, False, False)
        return c_x509.Extension(key_usage.oid, critical, key_usage)

    def _build_basic_constraints(self, ca=False, critical=False):
        bc = c_x509.BasicConstraints(ca, None)
        return c_x509.Extension(bc.oid, critical, bc)

    def test_filter_allowed_extensions(self):
        key_usage = self._build_key_usage(critical=True)

        actual = [e for e in v.filter_allowed_extensions([key_usage],
                                                         ['keyUsage'])]
        self.assertEqual([key_usage], actual)

    def test_filter_allowed_extensions_disallowed_but_not_critical(self):
        key_usage = self._build_key_usage()

        actual = [e for e in v.filter_allowed_extensions([key_usage],
                                                         ['subjectAltName'])]

        self.assertEqual([], actual)

    def test_filter_allowed_extensions_disallowed(self):
        key_usage = self._build_key_usage(critical=True)

        with self.assertRaises(CertificateValidationError):
            next(v.filter_allowed_extensions([key_usage], ['subjectAltName']))

    def test_merge_key_usage(self):
        key_usage = self._build_key_usage(critical=True)

        self.assertEqual(key_usage,
                         v._merge_key_usage(key_usage,
                                            ['Digital Signature',
                                             'Key Encipherment']))

    def test_merge_key_usage_disallowed_but_not_critical(self):
        key_usage = self._build_key_usage()
        expected = c_x509.KeyUsage(
            True, False, False, False, False, False, False, False, False)
        expected = c_x509.Extension(expected.oid, False, expected)

        self.assertEqual(expected,
                         v._merge_key_usage(key_usage,
                                            ['Digital Signature']))

    def test_merge_key_usage_disallowed(self):
        key_usage = self._build_key_usage(critical=True)

        with self.assertRaises(CertificateValidationError):
            v._merge_key_usage(key_usage, ['Digital Signature'])

    def test_disallow_ca_in_basic_constraints_not_critical(self):
        bc = self._build_basic_constraints(ca=True)
        expected = self._build_basic_constraints(ca=False)

        self.assertEqual(expected, v._disallow_ca_in_basic_constraints(bc))

    def test_disallow_ca_in_basic_constraints(self):
        bc = self._build_basic_constraints(ca=True, critical=True)

        with self.assertRaises(CertificateValidationError):
            v._disallow_ca_in_basic_constraints(bc)

    def test_disallow_ca_in_basic_constraints_with_non_ca(self):
        bc = self._build_basic_constraints(ca=False)

        self.assertEqual(bc, v._disallow_ca_in_basic_constraints(bc))

    def test_remove_ca_key_usage(self):
        contains_ca_key_usage = set([
            "Digital Signature", "Certificate Sign", "CRL Sign"])

        self.assertEqual(set(["Digital Signature"]),
                         v._remove_ca_key_usage(contains_ca_key_usage))

    def test_remove_ca_key_usage_cert_sign(self):
        contains_ca_key_usage = set(["Digital Signature", "Certificate Sign"])

        self.assertEqual(set(["Digital Signature"]),
                         v._remove_ca_key_usage(contains_ca_key_usage))

    def test_remove_ca_key_usage_crl_sign(self):
        contains_ca_key_usage = set(["Digital Signature", "CRL Sign"])

        self.assertEqual(set(["Digital Signature"]),
                         v._remove_ca_key_usage(contains_ca_key_usage))

    def test_remove_ca_key_usage_without_ca_usage(self):
        contains_ca_key_usage = set(["Digital Signature"])

        self.assertEqual(set(["Digital Signature"]),
                         v._remove_ca_key_usage(contains_ca_key_usage))

    def test_filter_extensions_disallows_ca_by_default(self):
        # Certificate Sign / CRL Sign are True here, and allowed_key_usage
        # below explicitly permits them, so the only thing that can strip
        # them is the allow_ca=False (default) handling in filter_extensions
        # -- mirrors test_filter_extensions_allow_ca, which exercises the
        # same inputs with allow_ca=True and expects them preserved.
        key_usage_value = c_x509.KeyUsage(
            True, False, True, False, False, True, True, False, False)
        key_usage = c_x509.Extension(key_usage_value.oid, False,
                                     key_usage_value)
        basic_constraints = self._build_basic_constraints(ca=True)

        CONF.set_override('allowed_extensions',
                          ['keyUsage', 'basicConstraints'], group='x509')
        CONF.set_override('allowed_key_usage',
                          ['Digital Signature', 'Key Encipherment',
                           'Certificate Sign', 'CRL Sign'], group='x509')

        filtered = v.filter_extensions([key_usage, basic_constraints])

        self.assertEqual(2, len(filtered))
        filtered_key_usage, filtered_basic_constraints = filtered

        # Certificate Sign and CRL Sign should have been stripped from the
        # allowed key usages since allow_ca defaults to False.
        self.assertFalse(filtered_key_usage.value.key_cert_sign)
        self.assertFalse(filtered_key_usage.value.crl_sign)

        # The CA flag should have been forced off.
        self.assertFalse(filtered_basic_constraints.value.ca)

    def test_filter_extensions_allow_ca(self):
        key_usage = self._build_key_usage()
        basic_constraints = self._build_basic_constraints(ca=True)

        CONF.set_override('allow_ca', True, group='x509')
        CONF.set_override('allowed_extensions',
                          ['keyUsage', 'basicConstraints'], group='x509')
        CONF.set_override('allowed_key_usage',
                          ['Digital Signature', 'Key Encipherment',
                           'Certificate Sign', 'CRL Sign'], group='x509')

        filtered = v.filter_extensions([key_usage, basic_constraints])

        self.assertEqual(2, len(filtered))
        filtered_key_usage, filtered_basic_constraints = filtered

        # The CA flag should be preserved when allow_ca is True.
        self.assertTrue(filtered_basic_constraints.value.ca)
        self.assertEqual(basic_constraints, filtered_basic_constraints)
        self.assertEqual(key_usage, filtered_key_usage)

    def test_filter_extensions_drops_disallowed_non_critical(self):
        key_usage = self._build_key_usage()

        CONF.set_override('allowed_extensions', [], group='x509')

        self.assertEqual([], v.filter_extensions([key_usage]))

    def test_filter_extensions_raises_on_disallowed_critical(self):
        key_usage = self._build_key_usage(critical=True)

        CONF.set_override('allowed_extensions', [], group='x509')

        with self.assertRaises(CertificateValidationError):
            v.filter_extensions([key_usage])
