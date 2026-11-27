.. -*- rst -*-

=================
 Magnum Stats API
=================

An admin user can get stats for the given tenant and also overall system stats.
A non-admin user can get self stats.

Show stats
==========

.. rest_method:: GET /v1/stats

Show Magnum cluster stats.

An admin user gets overall system stats, or the stats of the given
project when ``project_id`` is set. A non-admin user gets the stats of
their own project.

Response Codes
--------------

.. rest_status_code:: success status.yaml

   - 200

.. rest_status_code:: error status.yaml

   - 401
   - 403

Request
-------

.. rest_parameters:: parameters.yaml

  - project_id: project_id_query

Response
--------

.. rest_parameters:: parameters.yaml

  - clusters: clusters
  - nodes: nodes

Response Example
----------------

.. literalinclude:: samples/stats-get-resp.json
   :language: javascript
