# Copyright 2012 Nebula, Inc.
# Copyright 2013 IBM Corp.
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

# NOTE: Adapted from nova/tests/functional/api_samples_test_base.py. Magnum
# keeps a single set of samples, the ones api-ref/source includes, so there
# are no templates; responses are compared by structure instead.

"""Base class for tests checking the api-ref samples against the API."""

import json
import os

import magnum
from magnum.tests.unit.api import base as api_base

SAMPLES_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(magnum.__file__))),
    'api-ref', 'source', 'samples')

# Host used in the links of the samples
SAMPLE_HOST = 'http://10.164.180.104:9511'
TEST_HOST = 'http://localhost'

# Fields whose value depends on the test run or the deployment. Only their
# presence is compared, not their value or type.
VARIABLE_FIELDS = {
    'created_at', 'updated_at', 'id', 'uuid', 'cluster_id', 'cluster_uuid',
    'cluster_template_id', 'project_id', 'user_id', 'stack_id', 'href',
    'pem', 'csr', 'report_count', 'host', 'status_reason',
}

# Fields holding user defined keys. Only their type is compared.
FREEFORM_FIELDS = {
    'labels', 'labels_added', 'labels_overridden', 'labels_skipped',
    'node_labels',
}


def pretty_data(data):
    # The style most of the samples use
    return json.dumps(data, indent=3, separators=(',', ':')) + '\n'


def _json_type(value):
    if isinstance(value, bool):
        return 'boolean'
    if isinstance(value, (int, float)):
        return 'number'
    if isinstance(value, str):
        return 'string'
    if isinstance(value, list):
        return 'array'
    if isinstance(value, dict):
        return 'object'
    return 'null'


def compare(expected, actual, path='', variable=False, freeform=False):
    """Return differences between a sample and an API response.

    Objects must have the same keys. Values must have the same JSON type,
    a null on either side matching any type. Lists are compared item by
    item, each response item against the sample item at the same position
    (or the last one when the sample shows fewer).
    """
    if variable:
        return []
    errors = []
    exp_type, act_type = _json_type(expected), _json_type(actual)
    if 'null' in (exp_type, act_type):
        return errors
    if exp_type != act_type:
        return ['%s: sample has %s, API returns %s'
                % (path or '/', exp_type, act_type)]
    if freeform:
        return errors
    if isinstance(expected, dict):
        errors += _compare_dict(expected, actual, path)
    elif isinstance(expected, list) and expected:
        for i, item in enumerate(actual):
            errors += compare(expected[min(i, len(expected) - 1)], item,
                              '%s/%d' % (path, i))
    return errors


def _compare_dict(expected, actual, path):
    errors = []
    missing = sorted(set(actual) - set(expected))
    extra = sorted(set(expected) - set(actual))
    if missing:
        errors.append('%s: missing in sample: %s'
                      % (path or '/', ', '.join(missing)))
    if extra:
        errors.append('%s: not returned by the API: %s'
                      % (path or '/', ', '.join(extra)))
    for key in sorted(set(expected) & set(actual)):
        errors += compare(expected[key], actual[key],
                          '%s/%s' % (path, key), key in VARIABLE_FIELDS,
                          key in FREEFORM_FIELDS)
    return errors


def regenerate(expected, actual, freeform=False):
    """Update a sample to the structure of a response.

    Values already in the sample are kept, so the samples keep their
    realistic values; new fields take the value from the response. Fields
    keep the order of the sample, new ones are added at the end. Lists keep
    the items of the sample, each updated to the structure of the response
    item at the same position (or the last one).
    """
    exp_type, act_type = _json_type(expected), _json_type(actual)
    if 'null' in (exp_type, act_type) and exp_type != act_type:
        return actual if exp_type == 'null' and act_type in (
            'object', 'array') else expected
    if exp_type != act_type:
        return actual
    if freeform:
        return expected
    if isinstance(expected, dict):
        keys = [key for key in expected if key in actual]
        keys += [key for key in actual if key not in expected]
        return {key: (regenerate(expected[key], actual[key],
                                 key in FREEFORM_FIELDS)
                      if key in expected else actual[key])
                for key in keys}
    if isinstance(expected, list) and expected and actual:
        return [regenerate(item, actual[min(i, len(actual) - 1)])
                for i, item in enumerate(expected)]
    if isinstance(expected, list) and not expected:
        return actual
    return expected


class ApiSampleTestBase(api_base.FunctionalTest):
    """Check api-ref request and response samples against the API.

    Set GENERATE_SAMPLES to update the response samples to what the API
    returns instead of failing.
    """

    # Microversion requested, None for the minimum
    microversion = None

    def setUp(self):
        super(ApiSampleTestBase, self).setUp()
        self.generate_samples = os.getenv('GENERATE_SAMPLES') is not None

    def _sample_path(self, name):
        return os.path.join(SAMPLES_DIR, name + '.json')

    def _read_sample(self, name):
        path = self._sample_path(name)
        with open(path, encoding='utf-8') as f:
            content = f.read()
        try:
            return json.loads(content)
        except ValueError as e:
            self.fail('Sample %s is not valid JSON: %s' % (path, e))

    def _headers(self, admin=False, version=None):
        headers = {'X-Roles': 'admin' if admin else 'member'}
        version = version or self.microversion
        if version:
            headers['OpenStack-API-Version'] = 'container-infra %s' % version
        return headers

    def _request(self, method, url, req_sample=None, status=200,
                 admin=False, version=None):
        """Send a request, with a request sample as body if given."""
        kwargs = {'headers': self._headers(admin, version),
                  'expect_errors': True}
        if req_sample is not None:
            kwargs['params'] = self._read_sample(req_sample)
            response = getattr(self.app, method + '_json')(url, **kwargs)
        else:
            response = getattr(self.app, method)(url, **kwargs)
        self.assertEqual(
            status, response.status_int,
            '%s %s%s returned %s:\n%s'
            % (method.upper(), url,
               ' with sample %s' % req_sample if req_sample else '',
               response.status, response.text))
        return response

    def _verify_response(self, name, response):
        """Compare a response with the response sample."""
        actual = json.loads(
            json.dumps(response.json).replace(TEST_HOST, SAMPLE_HOST))
        if self.generate_samples and not os.path.exists(
                self._sample_path(name)):
            with open(self._sample_path(name), 'w') as f:
                f.write(pretty_data(actual))
            return
        sample = self._read_sample(name)
        errors = compare(sample, actual)
        if not errors:
            return
        if self.generate_samples:
            with open(self._sample_path(name), 'w') as f:
                f.write(pretty_data(regenerate(sample, actual)))
            return
        self.fail('Sample %s does not match the API response:\n  %s\n'
                  'Response:\n%s'
                  % (self._sample_path(name), '\n  '.join(errors),
                     pretty_data(actual)))
