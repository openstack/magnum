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

"""Check that the api-ref documents exactly the routes the API serves."""

import glob
import os
import re

from pecan import rest

import magnum
from magnum.api.controllers import base as controllers_base
from magnum.api.controllers import root
from magnum.tests import base

API_REF_SOURCE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(magnum.__file__))),
    'api-ref', 'source')

# Pecan RestController method name -> (HTTP method, whether the method
# addresses a single item and so takes the remaining path parameters)
REST_METHODS = {
    'get_all': ('GET', False),
    'get_one': ('GET', True),
    'get': ('GET', False),
    'post': ('POST', False),
    'put': ('PUT', True),
    'patch': ('PATCH', True),
    'delete': ('DELETE', True),
}


def _path_params(func):
    """Names of the arguments pecan takes from the URL path.

    Those are the mandatory arguments of the exposed function. When the
    function accepts a body, WSME passes it as the last argument.
    """
    funcdef = func._wsme_definition
    args = {}
    for arg in funcdef.arguments:
        args.setdefault(arg.name, arg)
    names = list(args)
    if funcdef.body_type is not None and names:
        names.pop()
    return [name for name in names if args[name].mandatory]


def _exposed_methods(controller):
    """Yield (name, func) for every method the controller exposes.

    Versioned methods are read from the class, looking them up on the
    instance requires a request to select the variant.
    """
    cls = type(controller)
    versioned = cls.__dict__.get(controllers_base.VER_METHOD_ATTR, {})
    for name, variants in versioned.items():
        newest = max(variants, key=lambda v: v.start_version)
        yield name, newest.func
    for name in dir(cls):
        if name.startswith('_') or name in versioned:
            continue
        func = getattr(cls, name)
        if getattr(func, '_pecan', None) and getattr(func, 'exposed', None):
            yield name, func


def _routes(controller, path='', parent_params=()):
    """Yield (HTTP method, path) for every route served by the controller."""
    custom_actions = getattr(controller, '_custom_actions', {})
    item_params = None
    for name, func in _exposed_methods(controller):
        if name in REST_METHODS:
            http_method, item = REST_METHODS[name]
            methods = [http_method]
            suffix = ''
        elif name in custom_actions:
            methods = custom_actions[name]
            item = False
            suffix = '/' + name
        else:
            continue
        url = path
        if item:
            params = _path_params(func)[len(parent_params):]
            if item_params is None or name == 'get_one':
                item_params = params
            url += ''.join('/{%s}' % param for param in params)
        url = (url + suffix) or '/'
        for method in methods:
            yield method, url

    cls = type(controller)
    for name in dir(cls):
        sub = getattr(cls, name)
        if name.startswith('_') or not isinstance(sub, rest.RestController):
            continue
        subpath = path
        sub_params = parent_params
        if item_params:
            # Nested controllers live under an item of the parent, pecan
            # passes the item ids as their first arguments.
            subpath += ''.join('/{%s}' % param for param in item_params)
            sub_params = parent_params + tuple(item_params)
        yield from _routes(sub, '%s/%s' % (subpath, name), sub_params)


def _normalize(path):
    path = re.sub(r'\{[^}]*\}', '{}', path)
    return path.rstrip('/') or '/'


def api_routes():
    return {(method, _normalize(path))
            for method, path in _routes(root.RootController())}


def api_ref_routes():
    routes = set()
    for inc in glob.glob(os.path.join(API_REF_SOURCE, '*.inc')):
        with open(inc) as f:
            for match in re.finditer(r'^\.\. rest_method::\s+(\S+)\s+(\S+)',
                                     f.read(), re.MULTILINE):
                routes.add((match.group(1).upper(),
                            _normalize(match.group(2))))
    return routes


def _format(routes):
    return '\n'.join('  %s %s' % route
                     for route in sorted(routes, key=lambda r: (r[1], r[0])))


class TestApiRef(base.TestCase):

    def test_api_ref_source_found(self):
        self.assertTrue(os.path.isdir(API_REF_SOURCE), API_REF_SOURCE)

    def test_all_routes_documented(self):
        missing = api_routes() - api_ref_routes()
        if missing:
            self.fail('API routes missing from api-ref/source/*.inc:\n%s'
                      % _format(missing))

    def test_all_documented_routes_exist(self):
        unknown = api_ref_routes() - api_routes()
        if unknown:
            self.fail('api-ref/source/*.inc documents routes the API does '
                      'not serve:\n%s' % _format(unknown))
