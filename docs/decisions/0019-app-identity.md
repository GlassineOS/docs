# 0019 — App identity: every app runs in a group named after its app id

## Context

Services in the person's session need to know which app is calling. The search service
keeps each collection for the app that made it, and the system has to say who the caller
is, because a caller could give any name for itself.

A Flatpak app carries its identity in its sandbox. Every other app is an ordinary process
of the person, and nothing marks which app it belongs to. On systems with systemd the
launcher starts each app in a control group named after it
(`app-<launcher>-<App.Id>-<n>.scope`), and services read the name from there. GlassineOS
has no systemd, so services could not tell one of its own apps from any other process.

The session already uses control groups for another purpose: the background manager moves
the processes of hidden apps into groups with little CPU, and freezes them there. Both uses
have to share one tree.

## Decision

- **An app's id is the name of its desktop entry.** An app that talks to services as an
  app has a reverse-DNS id ([0004](0004-domain-and-ids.md)), and uses the same id as its
  name on the session bus. An entry with another kind of name still gets a group of its
  own, but services that expect a reverse-DNS id do not accept it.
- **An app gets its identity from one launch helper.** It puts the new process into a
  control group named `app-glassine-<App.Id>-<n>.scope`, the same form as on systems with
  systemd, and then runs the app. Everything that starts an app uses it: the launcher,
  the session for the home app and for the key bindings that start an app, the
  session-bus service file of an app, and a command-line tool. A command-line tool has
  an app id and an entry of its own, which the launcher does not show. Services of the
  session are not apps and are started without it.
- **A service reads the caller's id from the name of the last group in the caller's
  group path**, wherever that group is in the tree. A Flatpak sandbox's own record comes
  first. A process in neither has no app id.
- **The app's group is always the innermost one.** The groups that carry the session's
  priorities (front, boosted, background, frozen) are the outer ones. An app's group is
  created inside the priority group its starter is in. When the background manager moves
  an app's process to another priority, it creates a group of the same name there and
  moves the process into it, and it removes app groups that are left empty.
- **Only root creates app groups.** The whole tree belongs to root and no part of it is
  handed to the person. The helper asks a small root program to create the group. That
  program accepts only an id that has a desktop entry in the system's application
  folders, which only root can write, and it moves only a process of the person who
  asked.
- **This is a naming convention, not a security boundary.** A program that runs as the
  person without a sandbox can start itself under the id of any installed app. Isolation
  between apps comes only from sandboxes (Flatpak).

### Why the priority groups are the outer ones

- The kernel cannot move or rename a group. A whole app can't be moved in one step, so
  moving always means a new group and one write for each process.
- A group that gives CPU settings to its child groups may hold no processes itself. The
  priority groups hold both: processes of apps that were started some other way, and app
  groups. This is allowed because the priority groups give their children no settings of
  their own. Weight, clamps and freezing stay on the priority group, and everything
  inside it shares them.
- The background manager decides for each process, not for each app. A root process that
  an app started, for example a package installation, is never slowed or frozen with the
  app. One setting on the app's own group would catch it.
- Services read only the last name of the path, so the id is the same at every priority
  and the service needs to know nothing about priorities.

## Consequences

- Recognition by group name is the same rule on GlassineOS and on systems with systemd.
  A service needs no code for either.
- An app that another app starts directly, not through the helper, stays in its
  starter's group and counts as that app. A command from a terminal is the terminal,
  unless the command uses the helper itself.
- A start that does not use the helper and does not come from an app has no id, for
  example a session-bus service file of another project that runs its program directly.
  Services refuse such a process, and it works as before in every other way.
- GlassineOS's own apps have entries named after their ids (`org.glassine.Planner`,
  `org.glassine.Settings`). When an entry is renamed, the package that renames it carries
  the person's favourites and per-app settings over to the new name on upgrade.
- In the unboosted front priority an app's group can become a scheduling unit of its
  own. That depends on where the session runs in the tree, and it can change how CPU
  time is shared between the apps in front and the desktop. With the foreground boost
  on, apps in front are already together in one group.
- The exact names (helper, root program, group paths) are in
  [GlassineOS/shell](https://github.com/GlassineOS/shell), which owns the session, the
  launcher and the background manager. The resolver is in
  [GlassineOS/search](https://github.com/GlassineOS/search).
- **To verify on the device:**
    1. An app started from the launcher is in a group named after its id. It keeps that
       name when it goes to the background, is frozen, and comes back.
    2. The planner's Ask and the command-line search tool are accepted by the search
       service, each under its own id.
    3. A start through the helper is not noticeably slower.
    4. Scrolling and pen latency of an app in front are unchanged with the foreground
       boost off.

## Status

Accepted 2026-12-05. The on-device checks in Consequences are owed.
