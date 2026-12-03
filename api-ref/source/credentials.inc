.. -*- rst -*-

=====================================
 Manage credentials for cluster
=====================================

Rotate the credentials a cluster uses to access OpenStack.

Rotate the credentials of a cluster
===================================

.. rest_method:: PATCH /v1/credentials/{cluster_ident}

Rotate the credential in use by a cluster. The rotation is done
synchronously.

.. note::

   Not all cluster drivers support credential rotation. If the driver of
   the cluster does not, the request fails with ``400 Bad Request``.

This request requires microversion 1.12 or later, for example the
``OpenStack-API-Version: container-infra 1.12`` header.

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

Response
--------

.. rest_parameters:: parameters.yaml

  - X-Openstack-Request-Id: request_id
  - uuid: cluster_id

Response Example
----------------

.. literalinclude:: samples/credential-rotate-resp.json
   :language: javascript
