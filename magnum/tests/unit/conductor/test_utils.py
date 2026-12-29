# Copyright 2015 Huawei Technologies Co.,LTD.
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
from unittest.mock import patch

from pycadf import cadftaxonomy as taxonomy
from wsme import types as wtypes

from magnum.conductor import utils
from magnum import objects
from magnum.objects import fields as m_fields
from magnum.tests import base


class TestConductorUtils(base.TestCase):

    def _test_retrieve_cluster(self, expected_cluster_uuid,
                               mock_cluster_get_by_uuid):
        expected_context = 'context'
        utils.retrieve_cluster(expected_context, expected_cluster_uuid)
        mock_cluster_get_by_uuid.assert_called_once_with(
            expected_context, expected_cluster_uuid)

    def get_fake_id(self):
        return '5d12f6fd-a196-4bf0-ae4c-1f639a523a52'

    def _get_type_uri(self):
        return 'service/security/account/user'

    @patch('magnum.objects.ClusterTemplate.get_by_uuid')
    def test_retrieve_cluster_template(self,
                                       mock_cluster_template_get_by_uuid):
        expected_context = 'context'
        expected_cluster_template_uuid = 'ClusterTemplate_uuid'

        cluster = objects.Cluster({})
        cluster.cluster_template_id = expected_cluster_template_uuid

        utils.retrieve_cluster_template(expected_context, cluster)

        mock_cluster_template_get_by_uuid.assert_called_once_with(
            expected_context,
            expected_cluster_template_uuid)

    @patch('oslo_utils.uuidutils.is_uuid_like')
    @patch('magnum.objects.Cluster.get_by_name')
    def test_retrieve_cluster_uuid_from_name(self, mock_cluster_get_by_name,
                                             mock_uuid_like):
        cluster = objects.Cluster(uuid='5d12f6fd-a196-4bf0-ae4c-1f639a523a52')
        mock_uuid_like.return_value = False
        mock_cluster_get_by_name.return_value = cluster
        cluster_uuid = utils.retrieve_cluster_uuid('context', 'fake_name')
        self.assertEqual('5d12f6fd-a196-4bf0-ae4c-1f639a523a52', cluster_uuid)

        mock_uuid_like.assert_called_once_with('fake_name')
        mock_cluster_get_by_name.assert_called_once_with('context',
                                                         'fake_name')

    @patch('oslo_utils.uuidutils.is_uuid_like')
    @patch('magnum.objects.Cluster.get_by_name')
    def test_retrieve_cluster_uuid_from_uuid(self, mock_cluster_get_by_name,
                                             mock_uuid_like):
        cluster_uuid = utils.retrieve_cluster_uuid(
            'context',
            '5d12f6fd-a196-4bf0-ae4c-1f639a523a52')
        self.assertEqual('5d12f6fd-a196-4bf0-ae4c-1f639a523a52', cluster_uuid)
        mock_uuid_like.return_value = True
        mock_cluster_get_by_name.assert_not_called()

    @patch('magnum.objects.Cluster.get_by_uuid')
    def test_retrieve_cluster_uuid(self, mock_get_by_uuid):
        mock_get_by_uuid.return_value = True
        utils.retrieve_cluster('context',
                               '5d12f6fd-a196-4bf0-ae4c-1f639a523a52')
        self.assertTrue(mock_get_by_uuid.called)

    @patch('magnum.objects.Cluster.get_by_name')
    def test_retrieve_cluster_name(self, mock_get_by_name):
        mock_get_by_name.return_value = mock.MagicMock()
        utils.retrieve_cluster('context', '1')
        self.assertTrue(mock_get_by_name.called)

    @patch('magnum.conductor.utils.resource.Resource')
    def test_get_request_audit_info_with_none_context(self, mock_resource):
        mock_resource.return_value = 'resource'
        result = utils._get_request_audit_info(context=None)
        self.assertTrue(mock_resource.called)
        self.assertEqual(result, 'resource')

    def _assert_for_user_project_domain_resource(self, result, ctxt, mock_res):
        mock_res.assert_called_once_with(typeURI=self._get_type_uri())
        self.assertEqual(result.user_id, ctxt.user_id)
        self.assertEqual(result.project_id, ctxt.project_id)
        self.assertEqual(result.domain_id, ctxt.domain_id)

    def _get_context(self, user_id=None, project_id=None, domain_id=None):
        context = self.mock_make_context()
        context.user_id = user_id
        context.project_id = project_id
        context.domain_id = domain_id
        return context

    @patch('magnum.conductor.utils.resource.Resource')
    def test_get_request_audit_info_with_none_userid(self, mock_resource):
        context = self._get_context(project_id='test_project_id',
                                    domain_id='test_domain_id')

        mock_resource.return_value = context
        result = utils._get_request_audit_info(context)
        self._assert_for_user_project_domain_resource(result, context,
                                                      mock_resource)

    @patch('magnum.conductor.utils.resource.Resource')
    def test_get_request_audit_info_with_none_projectid(self, mock_resource):
        context = self._get_context(user_id='test_user_id',
                                    domain_id='test_domain_id')

        mock_resource.return_value = context
        result = utils._get_request_audit_info(context)
        self._assert_for_user_project_domain_resource(result, context,
                                                      mock_resource)

    @patch('magnum.conductor.utils.resource.Resource')
    def test_get_request_audit_info_with_none_domainid(self, mock_resource):
        context = self._get_context(user_id='test_user_id',
                                    project_id='test_project_id')

        mock_resource.return_value = context
        result = utils._get_request_audit_info(context)
        self._assert_for_user_project_domain_resource(result, context,
                                                      mock_resource)

    @patch('magnum.conductor.utils.resource.Resource')
    def test_get_request_audit_info_with_none_domainid_userid(self,
                                                              mock_resource):

        context = self._get_context(project_id='test_project_id')
        mock_resource.return_value = context
        result = utils._get_request_audit_info(context)
        self._assert_for_user_project_domain_resource(result, context,
                                                      mock_resource)

    @patch('magnum.conductor.utils.resource.Resource')
    def test_get_request_audit_info_with_none_userid_projectid(self,
                                                               mock_resource):

        context = self._get_context(domain_id='test_domain_id')
        mock_resource.return_value = context
        result = utils._get_request_audit_info(context)
        self._assert_for_user_project_domain_resource(result, context,
                                                      mock_resource)

    @patch('magnum.conductor.utils.resource.Resource')
    def test_get_request_audit_info_with_none_domain_project_id(self,
                                                                mock_resource):

        context = self._get_context(user_id='test_user_id')
        mock_resource.return_value = context
        result = utils._get_request_audit_info(context)
        self._assert_for_user_project_domain_resource(result, context,
                                                      mock_resource)

    @patch('magnum.objects.ClusterTemplate.get_by_name')
    def test_retrieve_ct_by_name_or_uuid_from_name(self, mock_get_by_name):
        mock_get_by_name.return_value = mock.MagicMock()
        utils.retrieve_ct_by_name_or_uuid('context', 'my-template-name')
        mock_get_by_name.assert_called_once_with('context',
                                                 'my-template-name')

    @patch('magnum.objects.ClusterTemplate.get_by_uuid')
    def test_retrieve_ct_by_name_or_uuid_from_uuid(self, mock_get_by_uuid):
        mock_get_by_uuid.return_value = mock.MagicMock()
        template_uuid = '5d12f6fd-a196-4bf0-ae4c-1f639a523a52'
        utils.retrieve_ct_by_name_or_uuid('context', template_uuid)
        mock_get_by_uuid.assert_called_once_with('context', template_uuid)

    def test_get_event_target_with_none_cluster(self):
        target = utils._get_event_target()
        self.assertEqual('service/magnum/cluster', target.typeURI)

    def test_get_event_target_with_cluster(self):
        cluster_obj = mock.MagicMock()
        cluster_obj.uuid = '5d12f6fd-a196-4bf0-ae4c-1f639a523a52'
        cluster_obj.name = 'cluster_name'
        target = utils._get_event_target(cluster_obj=cluster_obj)
        self.assertEqual('5d12f6fd-a196-4bf0-ae4c-1f639a523a52', target.id)
        self.assertEqual('cluster_name', target.name)
        self.assertEqual('service/magnum/cluster', target.typeURI)

    def _get_fake_cluster(self, labels=None, docker_volume_size=None,
                          master_flavor_id=None, flavor_id=None):
        cluster = mock.MagicMock()
        cluster.uuid = 'cluster_uuid'
        cluster.project_id = 'cluster_project_id'
        cluster.labels = labels
        cluster.docker_volume_size = docker_volume_size
        cluster.master_flavor_id = master_flavor_id
        cluster.flavor_id = flavor_id
        cluster.cluster_template.image_id = 'template_image_id'
        cluster.cluster_template.docker_volume_size = 20
        cluster.cluster_template.master_flavor_id = 'template_master_flavor'
        cluster.cluster_template.flavor_id = 'template_flavor'
        return cluster

    def test_get_nodegroup_object_master(self):
        cluster = self._get_fake_cluster(labels={'foo': 'bar'},
                                         docker_volume_size=0,
                                         master_flavor_id=None)
        ng = utils._get_nodegroup_object(self.context, cluster,
                                         node_count=3, is_master=True)
        self.assertEqual('cluster_uuid', ng.cluster_id)
        self.assertEqual('cluster_project_id', ng.project_id)
        self.assertEqual({'foo': 'bar'}, ng.labels)
        self.assertEqual(3, ng.node_count)
        self.assertEqual('template_image_id', ng.image_id)
        # docker_volume_size on cluster is falsy(0), fallback to template
        self.assertEqual(20, ng.docker_volume_size)
        # master_flavor_id on cluster is None, fallback to template
        self.assertEqual('template_master_flavor', ng.flavor_id)
        self.assertEqual('master', ng.role)
        self.assertEqual('default-master', ng.name)
        self.assertTrue(ng.is_default)
        self.assertEqual(m_fields.ClusterStatus.CREATE_IN_PROGRESS,
                         ng.status)
        self.assertFalse(ng.obj_attr_is_set('min_node_count'))

    def test_get_nodegroup_object_worker_with_min_node_count(self):
        cluster = self._get_fake_cluster(
            labels={'min_node_count': 2},
            docker_volume_size=15,
            flavor_id='cluster_flavor')
        ng = utils._get_nodegroup_object(self.context, cluster,
                                         node_count=2, is_master=False)
        self.assertEqual({'min_node_count': '2'}, ng.labels)
        # docker_volume_size on cluster is truthy, no fallback
        self.assertEqual(15, ng.docker_volume_size)
        # flavor_id on cluster is truthy, no fallback
        self.assertEqual('cluster_flavor', ng.flavor_id)
        self.assertEqual('worker', ng.role)
        self.assertEqual('default-worker', ng.name)
        self.assertEqual(2, ng.min_node_count)

    def test_get_nodegroup_object_worker_without_min_node_count(self):
        cluster = self._get_fake_cluster(labels={}, flavor_id=None)
        ng = utils._get_nodegroup_object(self.context, cluster,
                                         node_count=1, is_master=False)
        self.assertEqual('worker', ng.role)
        # flavor_id on cluster is None, fallback to template
        self.assertEqual('template_flavor', ng.flavor_id)
        self.assertFalse(ng.obj_attr_is_set('min_node_count'))

    def test_get_nodegroup_object_labels_unset(self):
        cluster = self._get_fake_cluster(labels=wtypes.Unset)
        ng = utils._get_nodegroup_object(self.context, cluster,
                                         node_count=1, is_master=True)
        self.assertEqual({}, ng.labels)

    def test_get_nodegroup_object_labels_none(self):
        cluster = self._get_fake_cluster(labels=None)
        ng = utils._get_nodegroup_object(self.context, cluster,
                                         node_count=1, is_master=True)
        self.assertEqual({}, ng.labels)

    @patch('magnum.conductor.utils.rpc.get_notifier')
    def test_notify_about_cluster_operation_success(self, mock_get_notifier):
        mock_notifier = mock.MagicMock()
        mock_get_notifier.return_value = mock_notifier

        utils.notify_about_cluster_operation(
            self.context, 'create', taxonomy.OUTCOME_SUCCESS)

        self.assertTrue(mock_notifier.info.called)
        self.assertFalse(mock_notifier.error.called)

    @patch('magnum.conductor.utils.rpc.get_notifier')
    def test_notify_about_cluster_operation_failure(self, mock_get_notifier):
        mock_notifier = mock.MagicMock()
        mock_get_notifier.return_value = mock_notifier

        cluster_obj = mock.MagicMock()
        cluster_obj.uuid = '5d12f6fd-a196-4bf0-ae4c-1f639a523a52'
        cluster_obj.name = 'cluster_name'

        utils.notify_about_cluster_operation(
            self.context, 'create', taxonomy.OUTCOME_FAILURE,
            cluster_obj=cluster_obj)

        self.assertTrue(mock_notifier.error.called)
        self.assertFalse(mock_notifier.info.called)
