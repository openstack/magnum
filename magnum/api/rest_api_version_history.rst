REST API Version History
========================

This documents the changes made to the REST API with every
microversion change. The description for each version should be a
verbose one which has enough information to be suitable for use in
user documentation.

1.1
---

  This is the initial version of the v1.1 API which supports
  microversions. The v1.1 API is from the REST API users's point of
  view exactly the same as v1.0 except with strong input validation.

  A user can specify a header in the API request::

    OpenStack-API-Version: <version>

  where ``<version>`` is any valid api version for this API.

  If no version is specified then the API will behave as if a version
  request of v1.1 was requested.

1.2
---

  Support for async cluster (previously known as bay) operations

  Before v1.2 all magnum bay operations were synchronous and as a result API
  requests were blocked until response from HEAT service is received.
  With this change cluster-create/bay-create, cluster-update/bay-update and
  cluster-delete/bay-delete calls will be asynchronous.

1.3
---

  Rollback cluster (previously known as bay) on update failure

  User can enable rollback on bay update failure by specifying microversion
  1.3 in header({'OpenStack-API-Version': 'container-infra 1.3'}) and passing
  'rollback=True' when issuing cluster/bay update request.
  For example:-
  - http://XXX/v1/clusters/XXX/?rollback=True or
  - http://XXX/v1/bays/XXX/?rollback=True

1.4
---

  Add stats API

  An admin user can get total number of clusters and nodes for a specified
  tenant or for all the tenants and also a non-admin user can get self stats.
  For example:-
  - http://XXX/v1/stats or
  - http://XXX/v1/stats?project_id=<project-id> or
  - http://XXX/v1/stats?project_id=<project-id>&type=<stats-type>

1.5
---

  Support for cluster CA certificate rotation

  This gives admins a way to revoke access to an existing cluster once
  a user has been granted access.

1.6
---

  Add quotas API

  An admin user can set/update/delete/list quotas for the given tenant.
  A non-admin user can get self quota information.

1.7
---

  Add resize API

1.8
---

  Add upgrade API

1.9
---

  Add nodegroup API

  Allow create/update/delete/list of default-worker and additional nodegroups.

1.10
----

  Allow nodegroups with 0 nodes

  Allow the cluster to be created with node_count = 0 as well as to update
  existing nodegroups to have 0 nodes.

1.11
----

  Drop bay and baymodels objects from magnum source code

1.12
----

  Add credential API

  Allow the cluster to have its associated credential rotated.

1.13
----

  Add cluster_id field to cluster, deprecate stack_id

  The ``cluster_id`` field is introduced as a replacement for ``stack_id``
  in the cluster API response. Both fields map to the same underlying database
  column. From microversion 1.13, responses include ``cluster_id`` and omit
  the deprecated ``stack_id``. Clients using microversions prior to 1.13
  continue to see ``stack_id`` and will not see ``cluster_id``.

1.14
----

  Add node_labels and node_taints to nodegroup

  Allow users to set Kubernetes node labels and taints on the nodes that
  belong to a worker nodegroup. node_labels is a dict of string-to-string;
  node_taints is a list of {key, value, effect} objects where effect is one
  of NoSchedule, PreferNoSchedule or NoExecute. Both fields are nullable
  and may be supplied on create or updated via PATCH.

1.15
----

  Allow renaming a cluster

  The ``name`` attribute of a cluster can be changed with a ``replace``
  operation in a cluster PATCH request. Only the name stored in Magnum is
  changed; resources created by the driver keep the names they were given
  at creation time. Renaming a cluster does not trigger a driver update.
  A rename cannot be combined with other changes in the same request and
  is rejected while the cluster status is ``*_IN_PROGRESS``.
