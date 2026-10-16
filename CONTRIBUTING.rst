============================
So You Want to Contribute...
============================

For general information on contributing to OpenStack, please check out the
`contributor guide <https://docs.openstack.org/contributors/>`_ to get started.
It covers all the basics that are common to all OpenStack projects: the
accounts you need, the basics of interacting with our Gerrit review system,
how we communicate as a community, etc.

Below will cover the more project specific information you need to get started
with Magnum.

Reporting a Bug
~~~~~~~~~~~~~~~
.. Pretty self explanatory section, link directly to where people should
   report bugs for your project.

You found an issue and want to make sure we are aware of it? You can do so
on `Launchpad <https://bugs.launchpad.net/magnum>`_.

Communication
~~~~~~~~~~~~~~
.. This would be a good place to put the channel you chat in as a project;
   when/where your meeting is, the tags you prepend to your ML threads, etc.

- IRC channel: #openstack-containers
- Mailing list's prefix: [magnum]
- Currently, we have a weekly team meeting at 9:00 UTC, please check `here
  <https://opendev.org/opendev/irc-meetings/src/branch/master/meetings/containers-team-meeting.yaml>`_
  for more details.

Contacting the Core Team
~~~~~~~~~~~~~~~~~~~~~~~~~
.. This section should list the core team, their irc nicks, emails, timezones
   etc. If all this info is maintained elsewhere (i.e. a wiki), you can link
   to that instead of enumerating everyone here.

The list of current Magnum core reviewers is available on `gerrit
<https://review.opendev.org/#/admin/groups/473,members>`_.

New Feature Planning
~~~~~~~~~~~~~~~~~~~~
.. This section is for talking about the process to get a new feature in. Some
   projects use blueprints, some want specs, some want both! Some projects
   stick to a strict schedule when selecting what new features will be reviewed
   for a release.

Magnum uses Blueprints and Specs:

- Create a `Blueprint <https://blueprints.launchpad.net/magnum>`_ if the new
  feature is complex or substantial (e.g. requires a few Gerrit Changes).
  Commits should reference the blueprint.
- Create a `Spec <https://github.com/openstack/magnum-specs>`_ if there are
  changes to the API.
- Not all blueprints requires a spec.

Task Tracking
~~~~~~~~~~~~~~
.. This section is about where you track tasks- launchpad? storyboard? is
   there more  than one launchpad project? what's the name of the project
   group in storyboard?

We track our tasks in `Launchpad <https://bugs.launchpad.net/magnum>`_

Getting Your Patch Merged
~~~~~~~~~~~~~~~~~~~~~~~~~
.. This section should have info about what it takes to get something merged. Do
   you require one or two +2's before +W? Do some of your repos require unit
   test changes with all patches? etc.

Though we have a small number of core reviewers of the Magnum project, we still
need two +2 before ``Workflow +1``.

Project Team Lead Duties
------------------------
.. this section is where you can put PTL specific duties not already listed in
   the common PTL guide (linked below)  or if you already have them written
   up elsewhere, you can link to that doc here.

All common PTL duties are enumerated here in the `PTL guide
<https://docs.openstack.org/project-team-guide/ptl.html>`_.

