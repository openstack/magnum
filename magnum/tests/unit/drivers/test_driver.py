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

from stevedore import exception as stevedore_exception

from magnum.common import exception
from magnum.drivers.common import driver
from magnum.tests import base


class ConcreteDriver(driver.Driver):
    """A minimal concrete subclass used to exercise Driver's own defaults.

    Each abstract method here simply calls through to the base class
    implementation via super(), so calling these methods on an instance
    of this class executes (and thus covers) the code living in
    magnum/drivers/common/driver.py.
    """

    @property
    def provides(self):
        return super(ConcreteDriver, self).provides

    def create_cluster(self, context, cluster, cluster_create_timeout):
        return super(ConcreteDriver, self).create_cluster(
            context, cluster, cluster_create_timeout)

    def update_cluster(self, context, cluster, scale_manager=None,
                       rollback=False):
        return super(ConcreteDriver, self).update_cluster(
            context, cluster, scale_manager, rollback)

    def upgrade_cluster(self, context, cluster, cluster_template,
                        max_batch_size, nodegroup, scale_manager=None,
                        rollback=False):
        return super(ConcreteDriver, self).upgrade_cluster(
            context, cluster, cluster_template, max_batch_size, nodegroup,
            scale_manager, rollback)

    def delete_cluster(self, context, cluster):
        return super(ConcreteDriver, self).delete_cluster(context, cluster)

    def resize_cluster(self, context, cluster, resize_manager, node_count,
                       nodes_to_remove, nodegroup=None):
        return super(ConcreteDriver, self).resize_cluster(
            context, cluster, resize_manager, node_count, nodes_to_remove,
            nodegroup)

    def create_nodegroup(self, context, cluster, nodegroup):
        return super(ConcreteDriver, self).create_nodegroup(
            context, cluster, nodegroup)

    def update_nodegroup(self, context, cluster, nodegroup):
        return super(ConcreteDriver, self).update_nodegroup(
            context, cluster, nodegroup)

    def delete_nodegroup(self, context, cluster, nodegroup):
        return super(ConcreteDriver, self).delete_nodegroup(
            context, cluster, nodegroup)


class TestGetDefaultDriver(base.TestCase):

    def _make_entry_point(self, name):
        ep = mock.MagicMock()
        ep.name = name
        cls = mock.MagicMock()
        return ep, cls

    @mock.patch.object(driver.Driver, 'load_entry_points', autospec=True)
    def test_get_default_driver_from_config(self, mock_load):
        """Returns CONF.drivers.default_driver"""
        self.config(default_driver='heat-k8s', group='drivers')
        mock_load.return_value = iter([self._make_entry_point('heat-k8s')])
        result = driver.Driver.get_default_driver()
        self.assertEqual('heat-k8s', result)
        mock_load.assert_called_once()

    @mock.patch.object(driver.Driver, 'load_entry_points', autospec=True)
    def test_get_default_driver_from_config_not_registered(self, mock_load):
        """Raises ClusterDriverNotSupported when driver is absent."""
        self.config(default_driver='typo-driver', group='drivers')
        mock_load.return_value = iter([self._make_entry_point('heat-k8s')])
        self.assertRaises(exception.ClusterDriverNotSupported,
                          driver.Driver.get_default_driver)

    @mock.patch.object(driver.Driver, 'load_entry_points', autospec=True)
    def test_get_default_driver_first_sorted(self, mock_load):
        """Returns the alphabetically first driver when config is not set."""
        mock_load.return_value = iter([
            self._make_entry_point('zebra_driver'),
            self._make_entry_point('alpha_driver'),
            self._make_entry_point('mango_driver'),
        ])
        result = driver.Driver.get_default_driver()
        self.assertEqual('alpha_driver', result)

    @mock.patch.object(driver.Driver, 'load_entry_points', autospec=True)
    def test_get_default_driver_no_drivers(self, mock_load):
        """Returns None when no drivers are available and config is not set."""
        mock_load.return_value = iter([])
        result = driver.Driver.get_default_driver()
        self.assertIsNone(result)


class TestLoadEntryPoints(base.TestCase):

    def _make_entry_point(self, name):
        ep = mock.MagicMock()
        ep.name = name
        ep.load.return_value = 'class-for-%s' % name
        return ep

    @mock.patch('magnum.drivers.common.driver.metadata', autospec=True)
    def test_load_entry_points_skips_disabled(self, mock_metadata):
        self.config(disabled_drivers=['bad_driver'], group='drivers')
        ep_good = self._make_entry_point('good_driver')
        ep_bad = self._make_entry_point('bad_driver')
        mock_metadata.entry_points.return_value = [ep_good, ep_bad]

        result = list(driver.Driver.load_entry_points())

        self.assertEqual(1, len(result))
        self.assertEqual(ep_good, result[0][0])
        self.assertEqual('class-for-good_driver', result[0][1])
        ep_good.load.assert_called_once_with()
        ep_bad.load.assert_not_called()

    @mock.patch('magnum.drivers.common.driver.metadata', autospec=True)
    def test_load_entry_points_none_disabled(self, mock_metadata):
        self.config(disabled_drivers=[], group='drivers')
        ep_one = self._make_entry_point('driver_one')
        ep_two = self._make_entry_point('driver_two')
        mock_metadata.entry_points.return_value = [ep_one, ep_two]

        result = list(driver.Driver.load_entry_points())

        self.assertEqual(2, len(result))


class TestGetDrivers(base.TestCase):

    def setUp(self):
        super(TestGetDrivers, self).setUp()
        self.addCleanup(setattr, driver.Driver, 'definitions', None)
        driver.Driver.definitions = None

    def _make_def_class(self, provides):
        instance = mock.MagicMock()
        instance.provides = provides
        def_class = mock.MagicMock(return_value=instance)
        return def_class

    @mock.patch.object(driver.Driver, 'load_entry_points', autospec=True)
    def test_get_drivers_builds_definitions(self, mock_load):
        ep1 = mock.MagicMock()
        ep1.name = 'driver_one'
        def_class1 = self._make_def_class([
            {'server_type': 'st1', 'os': 'os1', 'coe': 'coe1'},
        ])

        ep2 = mock.MagicMock()
        ep2.name = 'driver_two'
        def_class2 = self._make_def_class([
            {'server_type': 'st2', 'os': 'os2', 'coe': 'coe2'},
        ])

        mock_load.return_value = iter([
            (ep1, def_class1),
            (ep2, def_class2),
        ])

        result = driver.Driver.get_drivers()

        self.assertEqual(
            {'entry_point_name': 'driver_one', 'class': def_class1},
            result[('st1', 'os1', 'coe1')])
        self.assertEqual(
            {'entry_point_name': 'driver_two', 'class': def_class2},
            result[('st2', 'os2', 'coe2')])
        mock_load.assert_called_once()

    @mock.patch.object(driver.Driver, 'load_entry_points', autospec=True)
    def test_get_drivers_is_memoized(self, mock_load):
        ep = mock.MagicMock()
        ep.name = 'driver_one'
        def_class = self._make_def_class([
            {'server_type': 'st1', 'os': 'os1', 'coe': 'coe1'},
        ])
        mock_load.return_value = iter([(ep, def_class)])

        first = driver.Driver.get_drivers()
        second = driver.Driver.get_drivers()

        self.assertIs(first, second)
        mock_load.assert_called_once()


class TestGetDriver(base.TestCase):

    def setUp(self):
        super(TestGetDriver, self).setUp()
        self.addCleanup(setattr, driver.Driver, 'definitions', None)
        driver.Driver.definitions = None

    @mock.patch(
        'magnum.drivers.common.driver.driver.DriverManager', autospec=True)
    def test_get_driver_by_name_success(self, mock_dm):
        sentinel_driver = mock.sentinel.driver_instance
        mock_dm.return_value.driver.return_value = sentinel_driver

        result = driver.Driver.get_driver(
            'server_type1', 'os1', 'coe1', driver_name='some_driver')

        self.assertEqual(sentinel_driver, result)
        mock_dm.assert_called_once_with('magnum.drivers', 'some_driver')

    @mock.patch(
        'magnum.drivers.common.driver.driver.DriverManager', autospec=True)
    def test_get_driver_by_name_not_found(self, mock_dm):
        mock_dm.side_effect = stevedore_exception.NoMatches()

        self.assertRaises(
            exception.ClusterDriverNotSupported,
            driver.Driver.get_driver,
            'server_type1', 'os1', 'coe1', driver_name='missing_driver')

    @mock.patch.object(driver.Driver, 'get_drivers', autospec=True)
    def test_get_driver_cluster_type_not_supported(self, mock_get_drivers):
        mock_get_drivers.return_value = {}

        self.assertRaises(
            exception.ClusterTypeNotSupported,
            driver.Driver.get_driver,
            'server_type1', 'os1', 'coe1')

    @mock.patch.object(driver.Driver, 'get_drivers', autospec=True)
    def test_get_driver_beta_not_enabled(self, mock_get_drivers):
        self.config(enabled_beta_drivers=[], group='drivers')
        beta_class = mock.MagicMock()
        beta_class.beta = True
        mock_get_drivers.return_value = {
            ('server_type1', 'os1', 'coe1'): {
                'entry_point_name': 'beta_driver',
                'class': beta_class,
            },
        }

        self.assertRaises(
            exception.ClusterTypeBetaNotEnabled,
            driver.Driver.get_driver,
            'server_type1', 'os1', 'coe1')

    @mock.patch(
        'magnum.drivers.common.driver.driver.DriverManager', autospec=True)
    @mock.patch.object(driver.Driver, 'get_drivers', autospec=True)
    def test_get_driver_beta_enabled(self, mock_get_drivers, mock_dm):
        self.config(enabled_beta_drivers=['beta_driver'], group='drivers')
        beta_class = mock.MagicMock()
        beta_class.beta = True
        mock_get_drivers.return_value = {
            ('server_type1', 'os1', 'coe1'): {
                'entry_point_name': 'beta_driver',
                'class': beta_class,
            },
        }
        sentinel_driver = mock.sentinel.driver_instance
        mock_dm.return_value.driver.return_value = sentinel_driver

        result = driver.Driver.get_driver('server_type1', 'os1', 'coe1')

        self.assertEqual(sentinel_driver, result)
        mock_dm.assert_called_once_with('magnum.drivers', 'beta_driver')

    @mock.patch(
        'magnum.drivers.common.driver.driver.DriverManager', autospec=True)
    @mock.patch.object(driver.Driver, 'get_drivers', autospec=True)
    def test_get_driver_non_beta(self, mock_get_drivers, mock_dm):
        non_beta_class = mock.MagicMock()
        non_beta_class.beta = False
        mock_get_drivers.return_value = {
            ('server_type1', 'os1', 'coe1'): {
                'entry_point_name': 'stable_driver',
                'class': non_beta_class,
            },
        }
        sentinel_driver = mock.sentinel.driver_instance
        mock_dm.return_value.driver.return_value = sentinel_driver

        result = driver.Driver.get_driver('server_type1', 'os1', 'coe1')

        self.assertEqual(sentinel_driver, result)
        mock_dm.assert_called_once_with('magnum.drivers', 'stable_driver')


class TestDriverBaseMethods(base.TestCase):
    """Exercise the concrete/default and abstract-method bodies on Driver."""

    def setUp(self):
        super(TestDriverBaseMethods, self).setUp()
        self.driver = ConcreteDriver()
        self.context = mock.MagicMock()
        self.cluster = mock.MagicMock()

    def test_update_cluster_status_returns_none(self):
        self.assertIsNone(
            self.driver.update_cluster_status(self.context, self.cluster))

    def test_pre_delete_cluster_returns_none(self):
        self.assertIsNone(
            self.driver.pre_delete_cluster(self.context, self.cluster))

    def test_get_monitor_returns_none(self):
        self.assertIsNone(
            self.driver.get_monitor(self.context, self.cluster))

    def test_get_scale_manager_returns_none(self):
        self.assertIsNone(
            self.driver.get_scale_manager(
                self.context, mock.MagicMock(), self.cluster))

    def test_rotate_credential_not_implemented(self):
        self.assertRaises(
            NotImplementedError,
            self.driver.rotate_credential, self.context, self.cluster)

    def test_rotate_ca_certificate_not_supported(self):
        self.assertRaises(
            exception.NotSupported,
            self.driver.rotate_ca_certificate, self.context, self.cluster)

    def test_validate_master_resize_not_supported(self):
        self.assertRaises(
            exception.MasterNGResizeNotSupported,
            self.driver.validate_master_resize, 3)

    def test_validate_master_size_valid(self):
        # Odd, positive node counts are valid and raise nothing.
        self.assertIsNone(self.driver.validate_master_size(1))
        self.assertIsNone(self.driver.validate_master_size(3))

    def test_validate_master_size_even_invalid(self):
        self.assertRaises(
            exception.MasterNGSizeInvalid,
            self.driver.validate_master_size, 2)

    def test_validate_master_size_less_than_one_invalid(self):
        self.assertRaises(
            exception.MasterNGSizeInvalid,
            self.driver.validate_master_size, 0)

    def test_provides_not_implemented(self):
        self.assertRaises(
            NotImplementedError, lambda: self.driver.provides)

    def test_create_cluster_not_implemented(self):
        self.assertRaises(
            NotImplementedError,
            self.driver.create_cluster, self.context, self.cluster, 60)

    def test_update_cluster_not_implemented(self):
        self.assertRaises(
            NotImplementedError,
            self.driver.update_cluster, self.context, self.cluster)

    def test_upgrade_cluster_not_implemented(self):
        self.assertRaises(
            NotImplementedError,
            self.driver.upgrade_cluster, self.context, self.cluster,
            mock.MagicMock(), 1, mock.MagicMock())

    def test_delete_cluster_not_implemented(self):
        self.assertRaises(
            NotImplementedError,
            self.driver.delete_cluster, self.context, self.cluster)

    def test_resize_cluster_not_implemented(self):
        self.assertRaises(
            NotImplementedError,
            self.driver.resize_cluster, self.context, self.cluster,
            mock.MagicMock(), 1, [])

    def test_create_nodegroup_not_implemented(self):
        self.assertRaises(
            NotImplementedError,
            self.driver.create_nodegroup, self.context, self.cluster,
            mock.MagicMock())

    def test_update_nodegroup_not_implemented(self):
        self.assertRaises(
            NotImplementedError,
            self.driver.update_nodegroup, self.context, self.cluster,
            mock.MagicMock())

    def test_delete_nodegroup_not_implemented(self):
        self.assertRaises(
            NotImplementedError,
            self.driver.delete_nodegroup, self.context, self.cluster,
            mock.MagicMock())
