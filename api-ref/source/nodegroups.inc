.. -*- rst -*-

======================
 Manage Node Groups
======================

Lists, shows details for, creates, updates and deletes node groups of a
cluster. A node group is a subset of the cluster nodes that share the same
configuration, such as flavor, image and labels.

The node group API requires microversion 1.9 or later, for example the
``OpenStack-API-Version: container-infra 1.9`` header.

List all node groups of a cluster
=================================

.. rest_method:: GET /v1/clusters/{cluster_ident}/nodegroups

List all node groups of a cluster.

Response Codes
--------------

.. rest_status_code:: success status.yaml

   - 200

.. rest_status_code:: error status.yaml

   - 401
   - 403
   - 404

Request
-------

.. rest_parameters:: parameters.yaml

  - cluster_ident: cluster_ident
  - limit: limit
  - marker: marker
  - role: role_query
  - sort_dir: sort_dir
  - sort_key: sort_key

Response
--------

.. rest_parameters:: parameters.yaml

  - X-Openstack-Request-Id: request_id
  - nodegroups: nodegroup_list
  - uuid: nodegroup_id
  - name: name
  - flavor_id: flavor_id
  - image_id: image_id
  - node_count: node_count
  - role: role
  - is_default: is_default
  - status: status
  - stack_id: stack_id

Response Example
----------------

.. literalinclude:: samples/nodegroup-get-all-resp.json
   :language: javascript

Show details of a node group
============================

.. rest_method:: GET /v1/clusters/{cluster_ident}/nodegroups/{nodegroup_ident}

Get all information of a node group.

Response Codes
--------------

.. rest_status_code:: success status.yaml

   - 200

.. rest_status_code:: error status.yaml

   - 401
   - 403
   - 404

Request
-------

.. rest_parameters:: parameters.yaml

  - cluster_ident: cluster_ident
  - nodegroup_ident: nodegroup_ident

Response
--------

.. rest_parameters:: parameters.yaml

  - X-Openstack-Request-Id: request_id
  - id: id_nodegroup
  - uuid: nodegroup_id
  - name: name
  - cluster_id: cluster_id
  - project_id: project_id_body
  - links: links
  - docker_volume_size: docker_volume_size
  - labels: labels
  - labels_overridden: labels_overridden
  - labels_added: labels_added
  - labels_skipped: labels_skipped
  - flavor_id: flavor_id
  - image_id: image_id
  - node_addresses: node_addresses
  - node_count: node_count
  - min_node_count: min_node_count
  - max_node_count: max_node_count
  - role: role
  - is_default: is_default
  - stack_id: stack_id
  - status: status
  - status_reason: status_reason
  - version: version
  - node_labels: node_labels
  - node_taints: node_taints
  - created_at: created_at
  - updated_at: updated_at

Response Example
----------------

.. literalinclude:: samples/nodegroup-get-one-resp.json
   :language: javascript

Create a node group
===================

.. rest_method:: POST /v1/clusters/{cluster_ident}/nodegroups

Create a new node group in a cluster. The node group is created
asynchronously. Without ``flavor_id`` or ``image_id`` the node group uses
the flavor of the cluster and the image of its cluster template.

Response Codes
--------------

.. rest_status_code:: success status.yaml

   - 202

.. rest_status_code:: error status.yaml

   - 400
   - 401
   - 403
   - 404
   - 409

Request
-------

.. rest_parameters:: parameters.yaml

  - cluster_ident: cluster_ident
  - name: name
  - flavor_id: flavor_id
  - image_id: image_id
  - docker_volume_size: docker_volume_size
  - node_count: node_count
  - min_node_count: min_node_count
  - max_node_count: max_node_count
  - role: role
  - labels: labels
  - merge_labels: merge_labels
  - node_labels: node_labels
  - node_taints: node_taints

Request Example
----------------

.. literalinclude:: samples/nodegroup-create-req.json
   :language: javascript

Response
--------

.. rest_parameters:: parameters.yaml

  - X-Openstack-Request-Id: request_id
  - uuid: nodegroup_id
  - name: name
  - cluster_id: cluster_id
  - project_id: project_id_body
  - links: links
  - labels: labels
  - labels_overridden: labels_overridden
  - labels_added: labels_added
  - labels_skipped: labels_skipped
  - flavor_id: flavor_id
  - image_id: image_id
  - node_count: node_count
  - min_node_count: min_node_count
  - max_node_count: max_node_count
  - role: role
  - is_default: is_default
  - node_labels: node_labels
  - node_taints: node_taints

Response Example
----------------

.. literalinclude:: samples/nodegroup-create-resp.json
   :language: javascript

Update a node group
===================

.. rest_method:: PATCH /v1/clusters/{cluster_ident}/nodegroups/{nodegroup_ident}

Update a node group using a JSON patch. Only ``min_node_count``,
``max_node_count``, ``node_labels`` and ``node_taints`` can be updated; use
the cluster resize action with ``nodegroup`` set to change ``node_count``.

Response Codes
--------------

.. rest_status_code:: success status.yaml

   - 202

.. rest_status_code:: error status.yaml

   - 400
   - 401
   - 403
   - 404

Request
-------

.. rest_parameters:: parameters.yaml

  - cluster_ident: cluster_ident
  - nodegroup_ident: nodegroup_ident
  - path: path
  - value: value
  - op: op

Request Example
----------------

.. literalinclude:: samples/nodegroup-update-req.json
   :language: javascript

Response
--------

.. rest_parameters:: parameters.yaml

  - X-Openstack-Request-Id: request_id
  - id: id_nodegroup
  - uuid: nodegroup_id
  - name: name
  - cluster_id: cluster_id
  - project_id: project_id_body
  - links: links
  - docker_volume_size: docker_volume_size
  - labels: labels
  - labels_overridden: labels_overridden
  - labels_added: labels_added
  - labels_skipped: labels_skipped
  - flavor_id: flavor_id
  - image_id: image_id
  - node_addresses: node_addresses
  - node_count: node_count
  - min_node_count: min_node_count
  - max_node_count: max_node_count
  - role: role
  - is_default: is_default
  - stack_id: stack_id
  - status: status
  - status_reason: status_reason
  - version: version
  - node_labels: node_labels
  - node_taints: node_taints
  - created_at: created_at
  - updated_at: updated_at

Response Example
----------------

.. literalinclude:: samples/nodegroup-get-one-resp.json
   :language: javascript

Delete a node group
===================

.. rest_method:: DELETE /v1/clusters/{cluster_ident}/nodegroups/{nodegroup_ident}

Delete a node group. Default node groups, created together with the
cluster, cannot be deleted.

Response Codes
--------------

.. rest_status_code:: success status.yaml

   - 204

.. rest_status_code:: error status.yaml

   - 400
   - 401
   - 403
   - 404

Request
-------

.. rest_parameters:: parameters.yaml

  - cluster_ident: cluster_ident
  - nodegroup_ident: nodegroup_ident

Response
--------

This request does not return anything in the response body.

.. rest_parameters:: parameters.yaml

  - X-Openstack-Request-Id: request_id
