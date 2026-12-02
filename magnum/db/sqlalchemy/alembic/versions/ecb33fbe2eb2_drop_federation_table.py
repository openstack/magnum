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

"""drop federation table

Revision ID: ecb33fbe2eb2
Revises: bc0efa38e6d6
Create Date: 2026-12-02 00:00:00.000000

"""

revision = 'ecb33fbe2eb2'
down_revision = 'bc0efa38e6d6'

from alembic import op  # noqa: E402


def upgrade():
    # The federation API was never implemented by any driver, so the
    # table holds no usable data.
    op.drop_table('federation')
