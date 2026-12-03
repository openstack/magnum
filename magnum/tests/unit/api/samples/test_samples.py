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

"""Check the api-ref samples against the API.

Every request sample is sent to the API and every response sample is
compared with what the API returns. Policy, the conductor and external
services are mocked; the controllers, WSME types and database are real.
"""

from unittest import mock

from oslo_utils import uuidutils

from magnum.api import attr_validator
from magnum.conductor import api as rpcapi
from magnum.drivers.common import driver
from magnum import objects
from magnum.tests.unit.api.samples import base
from magnum.tests.unit.objects import utils as obj_utils


class SampleTestBase(base.ApiSampleTestBase):

    def setUp(self):
        super(SampleTestBase, self).setUp()
        self._patch('magnum.common.policy.enforce', return_value=True)
        for name in ('validate_os_resources',
                     'validate_flavor_root_volume_size'):
            self._patch_object(attr_validator, name)
        self._patch_object(attr_validator, 'validate_image',
                           return_value={'name': 'fedora-atomic-latest',
                                         'os_distro': 'fedora-atomic'})
        # Policy is not under test, let requests use the test context
        self.mock_make_context.side_effect = None
        self.mock_make_context.return_value = self.context
        self._patch_object(driver.Driver, 'get_driver',
                           return_value=mock.MagicMock())

    def _patch(self, target, **kwargs):
        p = mock.patch(target, autospec=True, **kwargs)
        self.addCleanup(p.stop)
        return p.start()

    def _patch_object(self, obj, name, **kwargs):
        p = mock.patch.object(obj, name, autospec=True, **kwargs)
        self.addCleanup(p.stop)
        return p.start()

    def _create_cluster_template(self, **kwargs):
        sample = self._read_sample('cluster-create-req')
        kwargs.setdefault('uuid', sample['cluster_template_id'])
        return obj_utils.create_test_cluster_template(self.context, **kwargs)

    def _create_cluster(self, **kwargs):
        template = self._create_cluster_template()
        kwargs.setdefault('cluster_template_id', template.uuid)
        return obj_utils.create_test_cluster(self.context, **kwargs)


class TestVersions(SampleTestBase):

    def test_root(self):
        response = self._request('get', '/')
        self._verify_response('versions-get-resp', response)

    def test_v1(self):
        response = self._request('get', '/v1')
        self._verify_response('versions-01-get-resp', response)


class TestClusters(SampleTestBase):

    def setUp(self):
        super(TestClusters, self).setUp()

        def create(api, cluster, master_count, node_count, create_timeout):
            cluster.create()
            return cluster

        self._patch_object(rpcapi.API, 'cluster_create_async',
                           side_effect=create)
        self._patch_object(rpcapi.API, 'cluster_update_async')
        self._patch_object(rpcapi.API, 'cluster_delete_async')

    def test_create(self):
        self._create_cluster_template()
        response = self._request('post', '/v1/clusters',
                                 'cluster-create-req', status=202,
                                 version='latest')
        self._verify_response('cluster-create-resp', response)

    def test_list(self):
        self._create_cluster()
        response = self._request('get', '/v1/clusters', version='latest')
        self._verify_response('cluster-get-all-resp', response)

    def test_list_detail(self):
        self._create_cluster()
        response = self._request('get', '/v1/clusters/detail',
                                 version='latest')
        self._verify_response('cluster-get-all-detail-resp', response)

    def test_show(self):
        cluster = self._create_cluster()
        response = self._request('get', '/v1/clusters/%s' % cluster.uuid,
                                 version='latest')
        self._verify_response('cluster-get-one-resp', response)

    def test_update(self):
        cluster = self._create_cluster()
        response = self._request('patch', '/v1/clusters/%s' % cluster.uuid,
                                 'cluster-update-req', status=202,
                                 version='latest')
        self._verify_response('cluster-create-resp', response)

    def test_delete(self):
        cluster = self._create_cluster()
        self._request('delete', '/v1/clusters/%s' % cluster.uuid,
                      status=204, version='latest')


class TestClusterActions(SampleTestBase):

    def setUp(self):
        super(TestClusterActions, self).setUp()
        self._patch_object(rpcapi.API, 'cluster_resize_async')
        self._patch_object(rpcapi.API, 'cluster_upgrade')
        self.cluster = self._create_cluster()
        obj_utils.create_test_nodegroup(
            self.context, cluster_id=self.cluster.uuid,
            name='production_group', uuid=uuidutils.generate_uuid(),
            role='worker', is_default=False)

    def test_resize(self):
        response = self._request(
            'post', '/v1/clusters/%s/actions/resize' % self.cluster.uuid,
            'cluster-resize-req', status=202, version='latest')
        self._verify_response('cluster-resize-resp', response)

    def test_upgrade(self):
        sample = self._read_sample('cluster-upgrade-req')
        self._create_cluster_template(uuid=sample['cluster_template'],
                                      name='upgrade-template')
        # A non-default nodegroup can only be upgraded to the template the
        # cluster already uses.
        self.cluster.cluster_template_id = sample['cluster_template']
        self.cluster.save()
        response = self._request(
            'post', '/v1/clusters/%s/actions/upgrade' % self.cluster.uuid,
            'cluster-upgrade-req', status=202, version='latest')
        self._verify_response('cluster-upgrade-resp', response)


class TestNodeGroups(SampleTestBase):

    microversion = 'latest'

    def setUp(self):
        super(TestNodeGroups, self).setUp()
        self._patch_object(rpcapi.API, 'nodegroup_create_async')
        self._patch_object(rpcapi.API, 'nodegroup_update_async')
        self._patch_object(rpcapi.API, 'nodegroup_delete_async')
        self.cluster = self._create_cluster(api_address='https://1.2.3.4')
        self.url = '/v1/clusters/%s/nodegroups' % self.cluster.uuid
        self.nodegroup = obj_utils.create_test_nodegroup(
            self.context, cluster_id=self.cluster.uuid, name='worker-large',
            uuid=uuidutils.generate_uuid(), role='worker',
            is_default=False)

    def test_create(self):
        self.nodegroup.destroy()
        response = self._request('post', self.url, 'nodegroup-create-req',
                                 status=202)
        self._verify_response('nodegroup-create-resp', response)

    def test_list(self):
        response = self._request('get', self.url)
        self._verify_response('nodegroup-get-all-resp', response)

    def test_show(self):
        response = self._request('get', '%s/%s'
                                 % (self.url, self.nodegroup.uuid))
        self._verify_response('nodegroup-get-one-resp', response)

    def test_update(self):
        response = self._request('patch', '%s/%s'
                                 % (self.url, self.nodegroup.uuid),
                                 'nodegroup-update-req', status=202)
        self._verify_response('nodegroup-get-one-resp', response)

    def test_delete(self):
        self._request('delete', '%s/%s' % (self.url, self.nodegroup.uuid),
                      status=204)


class TestClusterTemplates(SampleTestBase):

    def setUp(self):
        super(TestClusterTemplates, self).setUp()
        glance = self._patch(
            'magnum.common.clients.OpenStackClients.glance').return_value
        glance.find_image.return_value = mock.Mock(
            os_distro='fedora-atomic', properties={})

    def test_create(self):
        response = self._request('post', '/v1/clustertemplates',
                                 'clustertemplate-create-req', status=201)
        self._verify_response('clustertemplate-create-resp', response)

    def test_list(self):
        self._create_cluster_template()
        response = self._request('get', '/v1/clustertemplates')
        self._verify_response('clustertemplate-get-all-resp', response)

    def test_list_detail(self):
        self._create_cluster_template()
        response = self._request('get', '/v1/clustertemplates/detail')
        self._verify_response('clustertemplate-get-all-resp', response)

    def test_show(self):
        template = self._create_cluster_template()
        response = self._request('get', '/v1/clustertemplates/%s'
                                 % template.uuid)
        self._verify_response('clustertemplate-create-resp', response)

    def test_update(self):
        template = self._create_cluster_template()
        response = self._request('patch', '/v1/clustertemplates/%s'
                                 % template.uuid,
                                 'clustertemplate-update-req')
        self._verify_response('clustertemplate-create-resp', response)

    def test_delete(self):
        template = self._create_cluster_template()
        self._request('delete', '/v1/clustertemplates/%s' % template.uuid,
                      status=204)


class TestCertificates(SampleTestBase):

    microversion = 'latest'

    def setUp(self):
        super(TestCertificates, self).setUp()
        sample = self._read_sample('certificates-ca-sign-req')
        self.cluster = self._create_cluster(uuid=sample['cluster_uuid'])
        conductor = self._patch('magnum.conductor.api.API').return_value

        def sign(cluster, certificate):
            certificate.pem = 'fake-pem'
            return certificate

        def get_ca(cluster, ca_cert_type=None):
            return objects.Certificate(
                self.context, project_id=cluster.project_id,
                user_id=cluster.user_id, cluster_uuid=cluster.uuid,
                pem='fake-pem')

        conductor.sign_certificate.side_effect = sign
        conductor.get_ca_certificate.side_effect = get_ca

    def test_show(self):
        response = self._request('get', '/v1/certificates/%s'
                                 % self.cluster.uuid)
        self._verify_response('certificates-ca-show-resp', response)

    def test_sign(self):
        response = self._request('post', '/v1/certificates',
                                 'certificates-ca-sign-req', status=201)
        self._verify_response('certificates-ca-sign-resp', response)

    def test_rotate(self):
        self._request('patch', '/v1/certificates/%s' % self.cluster.uuid,
                      status=202)


class TestCredentials(SampleTestBase):

    microversion = 'latest'

    def test_rotate(self):
        self._patch_object(rpcapi.API, 'credential_rotate')
        cluster = self._create_cluster()
        response = self._request('patch', '/v1/credentials/%s'
                                 % cluster.uuid, status=202)
        self._verify_response('credential-rotate-resp', response)


class TestQuotas(SampleTestBase):

    microversion = 'latest'

    def setUp(self):
        super(TestQuotas, self).setUp()
        self.context.is_admin = True
        self._patch('magnum.common.clients.OpenStackClients.keystone')
        self.sample = self._read_sample('quota-create-req')
        self.url = '/v1/quotas/%s/%s' % (self.sample['project_id'],
                                         self.sample['resource'])

    def _create_quota(self):
        return obj_utils.create_test_quota(
            self.context, project_id=self.sample['project_id'],
            resource=self.sample['resource'])

    def test_create(self):
        response = self._request('post', '/v1/quotas', 'quota-create-req',
                                 status=201, admin=True)
        self._verify_response('quota-create-resp', response)

    def test_list(self):
        self._create_quota()
        response = self._request('get', '/v1/quotas', admin=True)
        self._verify_response('quota-get-all-resp', response)

    def test_show(self):
        self._create_quota()
        response = self._request('get', self.url, admin=True)
        self._verify_response('quota-get-one-resp', response)

    def test_update(self):
        self._create_quota()
        response = self._request('patch', self.url, 'quota-update-req',
                                 status=202, admin=True)
        self._verify_response('quota-update-resp', response)

    def test_delete(self):
        self._create_quota()
        self._request('delete', self.url, status=204, admin=True)


class TestMagnumServices(SampleTestBase):

    def test_list(self):
        self.context.is_admin = True
        service = objects.MagnumService(
            self.context, id=1, host='fake-host', binary='magnum-conductor',
            disabled=False, disabled_reason=None, report_count=1,
            forced_down=False, last_seen_up=None, created_at=None,
            updated_at=None)
        self._patch_object(objects.MagnumService, 'list',
                           return_value=[service])
        self._patch('magnum.api.servicegroup.ServiceGroup.service_is_up',
                    return_value=True)
        response = self._request('get', '/v1/mservices', admin=True)
        self._verify_response('mservice-get-resp', response)


class TestStats(SampleTestBase):

    def test_show(self):
        self._create_cluster()
        response = self._request('get', '/v1/stats', version='latest')
        self._verify_response('stats-get-resp', response)
