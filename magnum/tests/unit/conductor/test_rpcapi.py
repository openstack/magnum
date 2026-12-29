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
"""
Unit Tests for :py:class:`magnum.conductor.rpcapi.API`.
"""

from unittest import mock


from magnum.conductor import api as conductor_rpcapi
from magnum import objects
from magnum.objects.fields import ClusterHealthStatus
from magnum.tests.unit.db import base
from magnum.tests.unit.db import utils as dbutils


class RPCAPITestCase(base.DbTestCase):

    def setUp(self):
        super(RPCAPITestCase, self).setUp()
        self.fake_cluster = dbutils.get_test_cluster(driver='fake-driver')
        self.fake_nodegroups = dbutils.get_nodegroups_for_cluster()
        self.fake_certificate = objects.Certificate.from_db_cluster(
            self.fake_cluster)
        self.fake_certificate.csr = 'fake-csr'

    def _test_rpcapi(self, method, rpc_method, **kwargs):
        rpcapi_cls = kwargs.pop('rpcapi_cls', conductor_rpcapi.API)
        # Some "_async" methods forward to the same underlying RPC message
        # name as their synchronous counterpart (e.g. cluster_create_async
        # sends 'cluster_create'). Allow callers to specify that name.
        rpc_name = kwargs.pop('rpc_name', method)
        kwargs.pop('version', None)
        rpcapi = rpcapi_cls(topic='fake-topic')

        expected_retval = 'hello world' if rpc_method == 'call' else None

        # The versioned-objects indirection API callbacks
        # (object_class_action_versions, object_action,
        # object_backport_versions) accept their own explicit `context`
        # argument and forward it as the first positional arg to
        # self._client.call/cast, instead of relying on the API instance's
        # self._context like every other RPC method does.
        #
        # Use a shallow copy here (not copy.deepcopy): the values are
        # forwarded by reference all the way through to self._client.call,
        # and some of them (e.g. versioned objects) don't implement
        # value-based __eq__, so a deep copy would compare unequal to the
        # original even when nothing is actually wrong.
        expected_msg = dict(kwargs)
        if 'context' in expected_msg:
            expected_context = expected_msg.pop('context')
        else:
            expected_context = rpcapi._context

        self.fake_args = None
        self.fake_kwargs = None

        def _fake_rpc_method(*args, **kwargs):
            self.fake_args = args
            self.fake_kwargs = kwargs
            if expected_retval:
                return expected_retval

        with mock.patch.object(
                rpcapi._client, rpc_method, autospec=True) as mock_method:
            mock_method.side_effect = _fake_rpc_method
            retval = getattr(rpcapi, method)(**kwargs)
            self.assertEqual(expected_retval, retval)

        self.assertEqual((expected_context, rpc_name), self.fake_args)
        self.assertEqual(expected_msg, self.fake_kwargs)

    def test_cluster_create(self):
        self._test_rpcapi('cluster_create',
                          'call',
                          version='1.0',
                          cluster=self.fake_cluster,
                          master_count=3,
                          node_count=4,
                          create_timeout=15)

    def test_cluster_delete(self):
        self._test_rpcapi('cluster_delete',
                          'call',
                          version='1.0',
                          uuid=self.fake_cluster['uuid'])

        self._test_rpcapi('cluster_delete',
                          'call',
                          version='1.1',
                          uuid=self.fake_cluster['name'])

    def test_cluster_update(self):
        self._test_rpcapi('cluster_update',
                          'call',
                          version='1.1',
                          cluster=self.fake_cluster['name'],
                          node_count=2,
                          health_status=ClusterHealthStatus.UNKNOWN,
                          health_status_reason={})

    def test_cluster_create_async(self):
        self._test_rpcapi('cluster_create_async',
                          'cast',
                          rpc_name='cluster_create',
                          version='1.0',
                          cluster=self.fake_cluster,
                          master_count=3,
                          node_count=4,
                          create_timeout=15)

    def test_cluster_delete_async(self):
        self._test_rpcapi('cluster_delete_async',
                          'cast',
                          rpc_name='cluster_delete',
                          version='1.0',
                          uuid=self.fake_cluster['uuid'])

    def test_cluster_update_async(self):
        self._test_rpcapi('cluster_update_async',
                          'cast',
                          rpc_name='cluster_update',
                          version='1.1',
                          cluster=self.fake_cluster['name'],
                          node_count=2,
                          health_status=ClusterHealthStatus.UNKNOWN,
                          health_status_reason={},
                          rollback=False)

    def test_cluster_resize(self):
        self._test_rpcapi('cluster_resize',
                          'call',
                          version='1.0',
                          cluster=self.fake_cluster,
                          node_count=2,
                          nodes_to_remove=[],
                          nodegroup=self.fake_nodegroups['worker'])

    def test_cluster_resize_async(self):
        self._test_rpcapi('cluster_resize_async',
                          'cast',
                          rpc_name='cluster_resize',
                          version='1.0',
                          cluster=self.fake_cluster,
                          node_count=2,
                          nodes_to_remove=[],
                          nodegroup=self.fake_nodegroups['worker'])

    def test_cluster_upgrade(self):
        cluster_template = self.fake_cluster['cluster_template_id']
        self._test_rpcapi('cluster_upgrade',
                          'call',
                          version='1.0',
                          cluster=self.fake_cluster,
                          cluster_template=cluster_template,
                          max_batch_size=1,
                          nodegroup=self.fake_nodegroups['worker'])

    def test_cluster_upgrade_async(self):
        cluster_template = self.fake_cluster['cluster_template_id']
        self._test_rpcapi('cluster_upgrade_async',
                          'call',
                          rpc_name='cluster_upgrade',
                          version='1.0',
                          cluster=self.fake_cluster,
                          cluster_template=cluster_template,
                          max_batch_size=1,
                          nodegroup=self.fake_nodegroups['worker'])

    def test_rotate_ca_certificate(self):
        self._test_rpcapi('rotate_ca_certificate',
                          'call',
                          version='1.0',
                          cluster=self.fake_cluster)

    def test_object_class_action_versions(self):
        self._test_rpcapi('object_class_action_versions',
                          'call',
                          version='1.0',
                          context=None,
                          objname='FakeObject',
                          objmethod='fake_method',
                          object_versions={'FakeObject': '1.0'},
                          args=[],
                          kwargs={})

    def test_object_action(self):
        self._test_rpcapi('object_action',
                          'call',
                          version='1.0',
                          context=None,
                          objinst='fake-objinst',
                          objmethod='fake_method',
                          args=[],
                          kwargs={})

    def test_object_backport_versions(self):
        self._test_rpcapi('object_backport_versions',
                          'call',
                          version='1.0',
                          context=None,
                          objinst='fake-objinst',
                          object_versions={'FakeObject': '1.0'})

    def test_nodegroup_create_async(self):
        self._test_rpcapi('nodegroup_create_async',
                          'cast',
                          rpc_name='nodegroup_create',
                          version='1.0',
                          cluster=self.fake_cluster,
                          nodegroup=self.fake_nodegroups['worker'])

    def test_nodegroup_delete_async(self):
        self._test_rpcapi('nodegroup_delete_async',
                          'cast',
                          rpc_name='nodegroup_delete',
                          version='1.0',
                          cluster=self.fake_cluster,
                          nodegroup=self.fake_nodegroups['worker'])

    def test_nodegroup_update_async(self):
        self._test_rpcapi('nodegroup_update_async',
                          'cast',
                          rpc_name='nodegroup_update',
                          version='1.0',
                          cluster=self.fake_cluster,
                          nodegroup=self.fake_nodegroups['worker'])

    def test_credential_rotate(self):
        self._test_rpcapi('credential_rotate',
                          'call',
                          version='1.0',
                          cluster=self.fake_cluster)

    def test_credential_rotate_async(self):
        self._test_rpcapi('credential_rotate_async',
                          'cast',
                          rpc_name='credential_rotate',
                          version='1.0',
                          cluster=self.fake_cluster)

    def test_ping_conductor(self):
        self._test_rpcapi('ping_conductor',
                          'call',
                          rpcapi_cls=conductor_rpcapi.ListenerAPI,
                          version='1.0')

    def test_sign_certificate(self):
        self._test_rpcapi('sign_certificate',
                          'call',
                          version='1.0',
                          cluster=self.fake_cluster,
                          certificate=self.fake_certificate)

    def test_get_ca_certificate(self):
        self._test_rpcapi('get_ca_certificate',
                          'call',
                          version='1.0',
                          cluster=self.fake_cluster,
                          ca_cert_type=None)

    def test_nodegroup_create(self):
        self._test_rpcapi('nodegroup_create',
                          'call',
                          version='1.0',
                          cluster=self.fake_cluster,
                          nodegroup=self.fake_nodegroups['worker'])

    def test_nodegroup_update(self):
        self._test_rpcapi('nodegroup_update',
                          'call',
                          version='1.0',
                          cluster=self.fake_cluster,
                          nodegroup=self.fake_nodegroups['worker'])

    def test_nodegroup_delete(self):
        self._test_rpcapi('nodegroup_delete',
                          'call',
                          version='1.0',
                          cluster=self.fake_cluster,
                          nodegroup=self.fake_nodegroups['worker'])
