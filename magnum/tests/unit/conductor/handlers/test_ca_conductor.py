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

from magnum.common import exception
from magnum.conductor.handlers import ca_conductor
from magnum.objects import fields
from magnum.tests import base


class TestSignConductor(base.TestCase):
    def setUp(self):
        super(TestSignConductor, self).setUp()
        self.ca_handler = ca_conductor.Handler()

    @mock.patch.object(ca_conductor, 'cert_manager', autospec=True)
    def test_sign_certificate(self, mock_cert_manager):
        mock_cluster = mock.MagicMock()
        mock_certificate = mock.MagicMock()
        mock_certificate.csr = 'fake-csr'
        mock_certificate.ca_cert_type = 'kubernetes'
        mock_cert_manager.sign_node_certificate.return_value = 'fake-pem'

        actual_cert = self.ca_handler.sign_certificate(self.context,
                                                       mock_cluster,
                                                       mock_certificate)

        mock_cert_manager.sign_node_certificate.assert_called_once_with(
            mock_cluster, 'fake-csr', 'kubernetes', context=self.context
        )
        self.assertEqual('fake-pem', actual_cert.pem)

    @mock.patch.object(ca_conductor, 'cert_manager', autospec=True)
    def test_sign_certificate_bytes_pem(self, mock_cert_manager):
        mock_cluster = mock.MagicMock()
        mock_certificate = mock.MagicMock()
        mock_certificate.csr = 'fake-csr'
        mock_certificate.ca_cert_type = 'kubernetes'
        mock_cert_manager.sign_node_certificate.return_value = b'fake-pem'

        actual_cert = self.ca_handler.sign_certificate(self.context,
                                                       mock_cluster,
                                                       mock_certificate)

        mock_cert_manager.sign_node_certificate.assert_called_once_with(
            mock_cluster, 'fake-csr', 'kubernetes', context=self.context
        )
        self.assertEqual('fake-pem', actual_cert.pem)

    @mock.patch.object(ca_conductor, 'cert_manager', autospec=True)
    def test_sign_certificate_no_ca_cert_type(self, mock_cert_manager):
        mock_cluster = mock.MagicMock()

        class FakeCertificate(object):
            csr = 'fake-csr'
            pem = None

        mock_certificate = FakeCertificate()
        mock_cert_manager.sign_node_certificate.return_value = 'fake-pem'

        actual_cert = self.ca_handler.sign_certificate(self.context,
                                                       mock_cluster,
                                                       mock_certificate)

        mock_cert_manager.sign_node_certificate.assert_called_once_with(
            mock_cluster, 'fake-csr', 'kubernetes', context=self.context
        )
        self.assertEqual('fake-pem', actual_cert.pem)

    @mock.patch.object(ca_conductor, 'cert_manager', autospec=True)
    def test_get_ca_certificate(self, mock_cert_manager):
        mock_cluster = mock.MagicMock()
        mock_cluster.uuid = 'cluster-uuid'
        mock_cluster.user_id = 'user-id'
        mock_cluster.project_id = 'project-id'
        mock_cert = mock.MagicMock()
        mock_cert.get_certificate.return_value = 'fake-pem'
        mock_cert_manager.get_cluster_ca_certificate.return_value = mock_cert

        actual_cert = self.ca_handler.get_ca_certificate(self.context,
                                                         mock_cluster)

        self.assertEqual(mock_cluster.uuid, actual_cert.cluster_uuid)
        self.assertEqual(mock_cluster.user_id, actual_cert.user_id)
        self.assertEqual(mock_cluster.project_id, actual_cert.project_id)
        self.assertEqual('fake-pem', actual_cert.pem)

    @mock.patch.object(ca_conductor, 'cert_manager', autospec=True)
    def test_get_ca_certificate_bytes_pem(self, mock_cert_manager):
        mock_cluster = mock.MagicMock()
        mock_cluster.uuid = 'cluster-uuid'
        mock_cluster.user_id = 'user-id'
        mock_cluster.project_id = 'project-id'
        mock_cert = mock.MagicMock()
        mock_cert.get_certificate.return_value = b'fake-pem'
        mock_cert_manager.get_cluster_ca_certificate.return_value = mock_cert

        actual_cert = self.ca_handler.get_ca_certificate(self.context,
                                                         mock_cluster)

        self.assertEqual(mock_cluster.uuid, actual_cert.cluster_uuid)
        self.assertEqual(mock_cluster.user_id, actual_cert.user_id)
        self.assertEqual(mock_cluster.project_id, actual_cert.project_id)
        self.assertEqual('fake-pem', actual_cert.pem)


class TestRotateCaCertificateConductor(base.TestCase):
    def setUp(self):
        super(TestRotateCaCertificateConductor, self).setUp()
        self.ca_handler = ca_conductor.Handler()

    @mock.patch.object(ca_conductor, 'conductor_utils', autospec=True)
    @mock.patch.object(ca_conductor, 'driver', autospec=True)
    @mock.patch.object(ca_conductor, 'cert_manager', autospec=True)
    def test_rotate_ca_certificate(self, mock_cert_manager, mock_driver,
                                   mock_conductor_utils):
        mock_cluster = mock.MagicMock()
        mock_cluster.uuid = 'cluster-uuid'
        mock_cluster.status = fields.ClusterStatus.CREATE_COMPLETE
        mock_cluster_driver = mock.MagicMock()
        mock_driver.Driver.get_driver_for_cluster.return_value = (
            mock_cluster_driver)

        actual_cluster = self.ca_handler.rotate_ca_certificate(
            self.context, mock_cluster)

        mock_cert_manager.generate_certificates_to_cluster.\
            assert_called_once_with(mock_cluster, context=self.context)
        mock_driver.Driver.get_driver_for_cluster.assert_called_once_with(
            self.context, mock_cluster)
        mock_cluster_driver.rotate_ca_certificate.assert_called_once_with(
            self.context, mock_cluster)
        self.assertEqual(fields.ClusterStatus.UPDATE_IN_PROGRESS,
                         mock_cluster.status)
        self.assertIsNone(mock_cluster.status_reason)
        mock_cluster.save.assert_called_once_with()
        self.assertFalse(mock_conductor_utils.
                         notify_about_cluster_operation.called)
        self.assertEqual(mock_cluster, actual_cluster)

    @mock.patch.object(ca_conductor, 'conductor_utils', autospec=True)
    def test_rotate_ca_certificate_invalid_status(self,
                                                  mock_conductor_utils):
        mock_cluster = mock.MagicMock()
        mock_cluster.uuid = 'cluster-uuid'
        mock_cluster.status = fields.ClusterStatus.CREATE_IN_PROGRESS

        self.assertRaises(exception.NotSupported,
                          self.ca_handler.rotate_ca_certificate,
                          self.context, mock_cluster)

        mock_conductor_utils.notify_about_cluster_operation.\
            assert_called_once()
        self.assertFalse(mock_cluster.save.called)

    @mock.patch.object(ca_conductor, 'conductor_utils', autospec=True)
    @mock.patch.object(ca_conductor, 'driver', autospec=True)
    @mock.patch.object(ca_conductor, 'cert_manager', autospec=True)
    def test_rotate_ca_certificate_failure(self, mock_cert_manager,
                                           mock_driver,
                                           mock_conductor_utils):
        mock_cluster = mock.MagicMock()
        mock_cluster.uuid = 'cluster-uuid'
        mock_cluster.status = fields.ClusterStatus.UPDATE_COMPLETE
        mock_cert_manager.generate_certificates_to_cluster.side_effect = (
            RuntimeError('boom'))

        self.assertRaises(RuntimeError,
                          self.ca_handler.rotate_ca_certificate,
                          self.context, mock_cluster)

        self.assertEqual(fields.ClusterStatus.UPDATE_FAILED,
                         mock_cluster.status)
        self.assertEqual('boom', mock_cluster.status_reason)
        mock_cluster.save.assert_called_once_with()
        mock_conductor_utils.notify_about_cluster_operation.\
            assert_called_once()
        self.assertFalse(mock_driver.Driver.get_driver_for_cluster.called)
