# Copyright 2015 Huawei Technologies Co.,LTD.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#    http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or
# implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import importlib
from unittest import mock

from openstack import exceptions as sdk_exceptions
import pecan

from magnum.api import validation as v
from magnum.common import exception
import magnum.conf
from magnum import objects
from magnum.tests import base
from magnum.tests.unit.objects import utils as obj_utils

CONF = magnum.conf.CONF


class TestValidation(base.BaseTestCase):

    def _test_enforce_cluster_type_supported(
            self, mock_cluster_template_get, mock_cluster_get_by_uuid,
            mock_pecan_request, cluster_type, assert_raised=False):
        mock_pecan_request.context = mock.Mock()

        @v.enforce_cluster_type_supported()
        def test(self, cluster):
            pass

        server_type, cluster_distro, coe = cluster_type
        cluster_template = obj_utils.get_test_cluster_template(
            mock_pecan_request.context, uuid='cluster_template_id',
            coe=coe, cluster_distro=cluster_distro, server_type=server_type)
        mock_cluster_template_get.return_value = cluster_template

        cluster = mock.MagicMock()
        cluster.cluster_template_id = 'cluster_template_id'
        cluster.cluster_template = cluster_template
        mock_cluster_get_by_uuid.return_value = cluster

        if assert_raised:
            return self.assertRaises(
                exception.ClusterTypeNotSupported, test, self, cluster)
        else:
            self.assertIsNone(test(self, cluster))

    @mock.patch(
        'magnum.drivers.common.driver.Driver.get_driver', autospec=True)
    @mock.patch('pecan.request', autospec=pecan.Request)
    @mock.patch('magnum.objects.Cluster.get_by_uuid', autospec=True)
    @mock.patch('magnum.objects.ClusterTemplate.get', autospec=True)
    def test_enforce_cluster_type_supported(
            self, mock_cluster_template_get, mock_cluster_get_by_uuid,
            mock_pecan_request, mock_get_driver):

        mock_get_driver.return_value = mock.MagicMock()
        cluster_type = ('vm', 'ubuntu', 'kubernetes')
        self._test_enforce_cluster_type_supported(
            mock_cluster_template_get, mock_cluster_get_by_uuid,
            mock_pecan_request, cluster_type)

    @mock.patch('pecan.request', autospec=pecan.Request)
    @mock.patch('magnum.objects.Cluster.get_by_uuid', autospec=True)
    @mock.patch('magnum.objects.ClusterTemplate.get', autospec=True)
    def test_enforce_cluster_type_not_supported(
            self, mock_cluster_template_get, mock_cluster_get_by_uuid,
            mock_pecan_request):

        cluster_type = ('vm', 'foo', 'kubernetes')
        exc = self._test_enforce_cluster_type_supported(
            mock_cluster_template_get, mock_cluster_get_by_uuid,
            mock_pecan_request, cluster_type, assert_raised=True)
        self.assertIn('Cluster type (vm, foo, kubernetes) is not supported',
                      exc.message)

    def _test_enforce_network_driver_types_create(
        self,
        network_driver_type,
        validator_allowed_network_drivers=None,
        validator_default_network_driver=None,
        coe="kubernetes",
        assert_raised=False,
    ):
        @v.enforce_network_driver_types_create()
        def test(self, cluster_template):
            pass

        cluster_template = mock.MagicMock()
        cluster_template.name = 'test_cluster_template'
        cluster_template.network_driver = network_driver_type
        cluster_template.coe = coe

        # NOTE(dalees): Patch the validator class variables directly, so the
        #               changes are removed after the test.
        with mock.patch.multiple(
            v.K8sValidator,
            supported_network_drivers=["flannel", "type1", "type2"],
            allowed_network_drivers=validator_allowed_network_drivers
            or v.K8sValidator.allowed_network_drivers,
            default_network_driver=validator_default_network_driver
            or v.K8sValidator.default_network_driver,
        ):
            if assert_raised:
                self.assertRaises(
                    exception.InvalidParameterValue,
                    test,
                    self,
                    cluster_template,
                )
            else:
                test(self, cluster_template)
        return cluster_template

    def test_enforce_network_driver_types_one_allowed_create(self):
        self._test_enforce_network_driver_types_create(
            network_driver_type="type1",
            validator_allowed_network_drivers=["type1"],
        )

    def test_enforce_network_driver_types_two_allowed_create(self):
        self._test_enforce_network_driver_types_create(
            network_driver_type="type1",
            validator_allowed_network_drivers=["type1", "type2"],
        )

    def test_enforce_network_driver_types_not_allowed_create(self):
        self._test_enforce_network_driver_types_create(
            network_driver_type="type1",
            validator_allowed_network_drivers=["type2"],
            assert_raised=True,
        )

    def test_enforce_network_driver_types_all_allowed_create(self):
        for driver in ['flannel', 'type1', 'type2']:
            self._test_enforce_network_driver_types_create(
                network_driver_type=driver,
                validator_allowed_network_drivers=["all"],
            )

    def test_enforce_network_driver_types_invalid_coe_create(self):
        self._test_enforce_network_driver_types_create(
            network_driver_type="flannel",
            coe="invalid_coe_type",
            assert_raised=True,
        )

    def test_enforce_network_driver_types_default_create(self):
        cluster_template = self._test_enforce_network_driver_types_create(
            network_driver_type=None
        )
        self.assertEqual("flannel", cluster_template.network_driver)

    def test_enforce_network_driver_types_default_config_create(self):
        cluster_template = self._test_enforce_network_driver_types_create(
            network_driver_type=None,
            validator_allowed_network_drivers=["type1"],
            validator_default_network_driver="type1",
        )
        self.assertEqual("type1", cluster_template.network_driver)

    def test_enforce_network_driver_types_default_invalid_create(self):
        self._test_enforce_network_driver_types_create(
            network_driver_type=None,
            validator_default_network_driver="invalid_driver",
            assert_raised=True,
        )

    @mock.patch('pecan.request', autospec=pecan.Request)
    @mock.patch('magnum.api.utils.get_resource', autospec=True)
    def _test_enforce_network_driver_types_update(
        self,
        mock_get_resource,
        mock_pecan_request,
        network_driver_type,
        validator_allowed_network_drivers=None,
        assert_raised=False,
    ):
        mock_pecan_request.context = mock.Mock()

        @v.enforce_network_driver_types_update()
        def test(self, cluster_template_ident, patch):
            pass

        cluster_template_ident = "test_uuid_or_name"

        patch = [{'path': '/network_driver', 'value': network_driver_type,
                  'op': 'replace'}]
        context = mock_pecan_request.context
        cluster_template = obj_utils.get_test_cluster_template(
            context, uuid=cluster_template_ident, coe='kubernetes')
        cluster_template.network_driver = network_driver_type
        mock_get_resource.return_value = cluster_template

        # NOTE(dalees): Patch the validator class variables directly, so the
        #               changes are removed after the test.
        with mock.patch.multiple(
            v.K8sValidator,
            supported_network_drivers=["flannel", "type1", "type2"],
            allowed_network_drivers=validator_allowed_network_drivers
            or v.K8sValidator.allowed_network_drivers,
        ):
            if assert_raised:
                self.assertRaises(
                    exception.InvalidParameterValue,
                    test,
                    self,
                    cluster_template_ident,
                    patch,
                )
            else:
                test(self, cluster_template_ident, patch)
                mock_get_resource.assert_called_once_with(
                    "ClusterTemplate", cluster_template_ident
                )

    def test_enforce_network_driver_types_one_allowed_update(self):
        self._test_enforce_network_driver_types_update(
            network_driver_type="type1",
            validator_allowed_network_drivers=["type1"],
        )

    def test_enforce_network_driver_types_two_allowed_update(self):
        self._test_enforce_network_driver_types_update(
            network_driver_type="type1",
            validator_allowed_network_drivers=["type1", "type2"],
        )

    def test_enforce_network_driver_types_not_allowed_update(self):
        self._test_enforce_network_driver_types_update(
            network_driver_type="type1",
            validator_allowed_network_drivers=["type2"],
            assert_raised=True,
        )

    def test_enforce_network_driver_types_all_allowed_update(self):
        for driver in ['flannel', 'type1', 'type2']:
            self._test_enforce_network_driver_types_update(
                network_driver_type=driver,
                validator_allowed_network_drivers=["all"],
            )

    def _test_enforce_volume_driver_types_create(
            self,
            volume_driver_type,
            coe='kubernetes',
            assert_raised=False):

        @v.enforce_volume_driver_types_create()
        def test(self, cluster_template):
            pass

        cluster_template = obj_utils.get_test_cluster_template(
            {}, name='test_cluster_template', coe=coe,
            volume_driver=volume_driver_type)

        if assert_raised:
            self.assertRaises(exception.InvalidParameterValue,
                              test, self, cluster_template)
        else:
            test(self, cluster_template)

    def test_enforce_volume_driver_types_valid_create(self):
        self._test_enforce_volume_driver_types_create(
            volume_driver_type='cinder')

    def test_enforce_volume_driver_types_invalid_create(self):
        self._test_enforce_volume_driver_types_create(
            volume_driver_type='type',
            assert_raised=True)

    def _test_enforce_server_type(
            self,
            server_type,
            coe='kubernetes',
            assert_raised=False):

        @v.enforce_server_type()
        def test(self, cluster_template):
            pass

        cluster_template = obj_utils.get_test_cluster_template(
            {}, name='test_cluster_template', coe=coe,
            server_type=server_type)

        if assert_raised:
            self.assertRaises(exception.InvalidParameterValue,
                              test, self, cluster_template)
        else:
            test(self, cluster_template)

    def test_enforce_server_type_valid_vm(self):
        self._test_enforce_server_type(
            server_type='vm')

    def test_enforce_server_type_valid_bm(self):
        self._test_enforce_server_type(
            server_type='bm')

    def test_enforce_server_type_invalid(self):
        self._test_enforce_server_type(
            server_type='invalid',
            assert_raised=True)

    @mock.patch('pecan.request', autospec=pecan.Request)
    @mock.patch('magnum.api.utils.get_resource', autospec=True)
    def _test_enforce_volume_driver_types_update(
            self,
            mock_get_resource,
            mock_pecan_request,
            volume_driver_type,
            op,
            assert_raised=False):
        mock_pecan_request.context = mock.Mock()

        @v.enforce_volume_driver_types_update()
        def test(self, cluster_template_ident, patch):
            pass

        cluster_template_ident = 'test_uuid_or_name'
        patch = [{'path': '/volume_driver', 'value': volume_driver_type,
                  'op': op}]
        context = mock_pecan_request.context
        cluster_template = obj_utils.get_test_cluster_template(
            context, uuid=cluster_template_ident, coe='kubernetes')
        mock_get_resource.return_value = cluster_template

        # Reload the validator module so that ClusterTemplate configs are
        # re-evaluated.
        importlib.reload(v)
        validator = v.K8sValidator

        with mock.patch.multiple(
            validator, supported_volume_driver=["cinder"]
        ):
            if assert_raised:
                self.assertRaises(
                    exception.InvalidParameterValue,
                    test,
                    self,
                    cluster_template_ident,
                    patch,
                )
            else:
                test(self, cluster_template_ident, patch)
                mock_get_resource.assert_called_once_with(
                    "ClusterTemplate", cluster_template_ident
                )

    def test_enforce_volume_driver_types_supported_replace_update(self):
        self._test_enforce_volume_driver_types_update(
            volume_driver_type='cinder',
            op='replace')

    def test_enforce_volume_driver_types_not_supported_replace_update(self):
        self._test_enforce_volume_driver_types_update(
            volume_driver_type='type1',
            op='replace',
            assert_raised=True)

    def test_enforce_volume_driver_types_supported_add_update(self):
        self._test_enforce_volume_driver_types_update(
            volume_driver_type='cinder',
            op='add')

    def test_enforce_volume_driver_types_not_supported_add_update(self):
        self._test_enforce_volume_driver_types_update(
            volume_driver_type='type1',
            op='add',
            assert_raised=True)

    def test_enforce_volume_driver_types_remove_update(self):
        self._test_enforce_volume_driver_types_update(
            volume_driver_type='cinder',
            op='remove')

    def test_validate_cluster_properties(self):
        allowed_properties = v.cluster_update_allowed_properties
        for field in objects.Cluster.fields:
            if field in allowed_properties:
                v.validate_cluster_properties(set([field]))
            else:
                self.assertRaises(exception.InvalidParameterValue,
                                  v.validate_cluster_properties, set([field]))

    def test_validate_cluster_properties_rename(self):
        allowed_properties = v.cluster_rename_allowed_properties
        self.assertIn('name', allowed_properties)
        for field in objects.Cluster.fields:
            if field in allowed_properties:
                v.validate_cluster_properties(set([field]),
                                              allowed_properties)
            else:
                self.assertRaises(exception.InvalidParameterValue,
                                  v.validate_cluster_properties,
                                  set([field]), allowed_properties)

    @mock.patch('pecan.request', autospec=pecan.Request)
    @mock.patch('magnum.common.clients.OpenStackClients', autospec=True)
    def test_enforce_driver_supported_image_not_found(
            self, mock_os_clients, mock_pecan_request):
        mock_pecan_request.context = mock.Mock()

        @v.enforce_driver_supported()
        def test(self, cluster_template):
            pass

        mock_os_clients.return_value.glance.return_value.find_image\
            .side_effect = exception.ResourceNotFound(
                name='image', id='test-image-id')
        cluster_template = mock.MagicMock()
        cluster_template.cluster_distro = None
        cluster_template.driver = None
        cluster_template.image_id = 'test-image-id'

        self.assertRaises(exception.ImageNotFound,
                          test, self, cluster_template)

    @mock.patch('pecan.request', autospec=pecan.Request)
    @mock.patch('magnum.common.clients.OpenStackClients', autospec=True)
    def test_enforce_driver_supported_image_not_found_sdk(
            self, mock_os_clients, mock_pecan_request):
        mock_pecan_request.context = mock.Mock()

        @v.enforce_driver_supported()
        def test(self, cluster_template):
            pass

        mock_os_clients.return_value.glance.return_value.find_image\
            .side_effect = sdk_exceptions.NotFoundException()
        cluster_template = mock.MagicMock()
        cluster_template.cluster_distro = None
        cluster_template.driver = None
        cluster_template.image_id = 'test-image-id'

        self.assertRaises(exception.ImageNotFound,
                          test, self, cluster_template)

    @mock.patch('pecan.request', autospec=pecan.Request)
    @mock.patch('magnum.common.clients.OpenStackClients', autospec=True)
    def test_enforce_driver_supported_image_forbidden(
            self, mock_os_clients, mock_pecan_request):
        mock_pecan_request.context = mock.Mock()

        @v.enforce_driver_supported()
        def test(self, cluster_template):
            pass

        mock_os_clients.return_value.glance.return_value.find_image\
            .side_effect = sdk_exceptions.ForbiddenException()
        cluster_template = mock.MagicMock()
        cluster_template.cluster_distro = None
        cluster_template.driver = None
        cluster_template.image_id = 'test-image-id'

        self.assertRaises(exception.ImageNotAuthorized,
                          test, self, cluster_template)

    @mock.patch('pecan.request', autospec=pecan.Request)
    @mock.patch('magnum.common.clients.OpenStackClients', autospec=True)
    def test_enforce_driver_supported_image_os_distro_unset(
            self, mock_os_clients, mock_pecan_request):
        mock_pecan_request.context = mock.Mock()

        @v.enforce_driver_supported()
        def test(self, cluster_template):
            pass

        mock_os_clients.return_value.glance.return_value.find_image\
            .return_value = mock.MagicMock(os_distro=None, properties={})
        cluster_template = mock.MagicMock()
        cluster_template.cluster_distro = None
        cluster_template.driver = None
        cluster_template.image_id = 'test-image-id'

        self.assertRaises(exception.OSDistroFieldNotFound,
                          test, self, cluster_template)

    @mock.patch(
        'magnum.drivers.common.driver.Driver.get_driver', autospec=True)
    def test_enforce_driver_supported_user_driver_skips_image(
            self, mock_get_driver):
        """When driver and cluster_distro are set, image is not fetched."""

        @v.enforce_driver_supported()
        def test(self, cluster_template):
            pass

        mock_get_driver.return_value = mock.MagicMock()
        cluster_template = mock.MagicMock()
        cluster_template.cluster_distro = 'ubuntu'
        cluster_template.driver = 'user_driver'
        cluster_template.server_type = 'vm'
        cluster_template.coe = 'kubernetes'

        test(self, cluster_template)

        mock_get_driver.assert_called_once_with('vm', 'ubuntu', 'kubernetes',
                                                'user_driver')

    @mock.patch(
        'magnum.drivers.common.driver.Driver.get_driver', autospec=True)
    @mock.patch(
        'magnum.drivers.common.driver.Driver.get_default_driver',
        autospec=True)
    @mock.patch('pecan.request', autospec=pecan.Request)
    @mock.patch('magnum.common.clients.OpenStackClients', autospec=True)
    def test_enforce_driver_supported_falls_back_to_default(
            self, mock_os_clients, mock_pecan_request,
            mock_get_default, mock_get_driver):
        """get_default_driver() is used when no driver from image or user."""
        mock_pecan_request.context = mock.Mock()

        @v.enforce_driver_supported()
        def test(self, cluster_template):
            pass

        mock_os_clients.return_value.glance.return_value.find_image\
            .return_value = mock.MagicMock(
                os_distro='ubuntu',
                properties={})
        mock_get_default.return_value = 'default_driver'
        mock_get_driver.return_value = mock.MagicMock()
        cluster_template = mock.MagicMock()
        cluster_template.cluster_distro = None
        cluster_template.driver = None
        cluster_template.image_id = 'test-image-id'
        cluster_template.server_type = 'vm'
        cluster_template.coe = 'kubernetes'

        test(self, cluster_template)

        mock_get_default.assert_called_once()
        mock_get_driver.assert_called_once_with('vm', 'ubuntu', 'kubernetes',
                                                'default_driver')

    @mock.patch(
        'magnum.drivers.common.driver.Driver.get_driver', autospec=True)
    @mock.patch(
        'magnum.drivers.common.driver.Driver.get_default_driver',
        autospec=True)
    @mock.patch('pecan.request', autospec=pecan.Request)
    @mock.patch('magnum.common.clients.OpenStackClients', autospec=True)
    def test_enforce_driver_supported_image_driver_skips_default(
            self, mock_os_clients, mock_pecan_request,
            mock_get_default, mock_get_driver):
        """get_default_driver() is not called when image provides a driver."""
        mock_pecan_request.context = mock.Mock()

        @v.enforce_driver_supported()
        def test(self, cluster_template):
            pass

        mock_os_clients.return_value.glance.return_value.find_image\
            .return_value = mock.MagicMock(
                os_distro='ubuntu',
                properties={'magnum_driver': 'image_driver'})
        mock_get_driver.return_value = mock.MagicMock()
        cluster_template = mock.MagicMock()
        cluster_template.cluster_distro = None
        cluster_template.driver = None
        cluster_template.image_id = 'test-image-id'
        cluster_template.server_type = 'vm'
        cluster_template.coe = 'kubernetes'

        test(self, cluster_template)

        mock_get_default.assert_not_called()
        mock_get_driver.assert_called_once_with('vm', 'ubuntu', 'kubernetes',
                                                'image_driver')

    @mock.patch(
        'magnum.drivers.common.driver.Driver.get_driver', autospec=True)
    @mock.patch('pecan.request', autospec=pecan.Request)
    @mock.patch('magnum.common.clients.OpenStackClients', autospec=True)
    def test_enforce_driver_supported_user_driver_preserved_without_distro(
            self, mock_os_clients, mock_pecan_request, mock_get_driver):
        """User-supplied driver is not overwritten even when image has one."""
        mock_pecan_request.context = mock.Mock()

        @v.enforce_driver_supported()
        def test(self, cluster_template):
            pass

        mock_os_clients.return_value.glance.return_value.find_image\
            .return_value = mock.MagicMock(
                os_distro='ubuntu',
                properties={'magnum_driver': 'image_driver'})
        mock_get_driver.return_value = mock.MagicMock()
        cluster_template = mock.MagicMock()
        cluster_template.cluster_distro = None
        cluster_template.driver = 'user_driver'
        cluster_template.image_id = 'test-image-id'
        cluster_template.server_type = 'vm'
        cluster_template.coe = 'kubernetes'

        test(self, cluster_template)

        # Image is fetched for cluster_distro but user driver is kept.
        mock_get_driver.assert_called_once_with('vm', 'ubuntu', 'kubernetes',
                                                'user_driver')
        self.assertEqual('user_driver', cluster_template.driver)

    @mock.patch(
        'magnum.drivers.common.driver.Driver.get_driver', autospec=True)
    @mock.patch(
        'magnum.drivers.common.driver.Driver.get_default_driver',
        autospec=True)
    @mock.patch('pecan.request', autospec=pecan.Request)
    @mock.patch('magnum.common.clients.OpenStackClients', autospec=True)
    def test_enforce_driver_supported_writes_resolved_driver_back(
            self, mock_os_clients, mock_pecan_request,
            mock_get_default, mock_get_driver):
        """Resolved driver is written back to cluster_template.driver."""
        mock_pecan_request.context = mock.Mock()

        @v.enforce_driver_supported()
        def test(self, cluster_template):
            pass

        mock_os_clients.return_value.glance.return_value.find_image\
            .return_value = mock.MagicMock(
                os_distro='ubuntu',
                properties={})
        mock_get_default.return_value = 'default_driver'
        mock_get_driver.return_value = mock.MagicMock()
        cluster_template = mock.MagicMock()
        cluster_template.cluster_distro = None
        cluster_template.driver = None
        cluster_template.image_id = 'test-image-id'
        cluster_template.server_type = 'vm'
        cluster_template.coe = 'kubernetes'

        test(self, cluster_template)

        self.assertEqual('default_driver', cluster_template.driver)

    @mock.patch('pecan.request', autospec=pecan.Request)
    @mock.patch('magnum.common.clients.OpenStackClients', autospec=True)
    def test_enforce_valid_project_id_on_create_success(
            self, mock_os_clients, mock_pecan_request):
        mock_pecan_request.context = mock.Mock()

        @v.enforce_valid_project_id_on_create()
        def test(self, quota):
            pass

        mock_os_clients.return_value.keystone.return_value\
            .client.get_project.return_value = mock.MagicMock()

        quota = mock.MagicMock()
        quota.project_id = 'valid-project-id'

        # Should not raise anything
        test(self, quota)

        mock_os_clients.return_value.keystone.return_value\
            .client.get_project.assert_called_once_with('valid-project-id')

    @mock.patch('pecan.request', autospec=pecan.Request)
    @mock.patch('magnum.common.clients.OpenStackClients', autospec=True)
    def test_enforce_valid_project_id_on_create_project_not_found(
            self, mock_os_clients, mock_pecan_request):
        mock_pecan_request.context = mock.Mock()

        @v.enforce_valid_project_id_on_create()
        def test(self, quota):
            pass

        mock_os_clients.return_value.keystone.return_value\
            .client.get_project.side_effect = sdk_exceptions.ResourceNotFound()

        quota = mock.MagicMock()
        quota.project_id = 'nonexistent-project-id'

        self.assertRaises(exception.ProjectNotFound, test, self, quota)
