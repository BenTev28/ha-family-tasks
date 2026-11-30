# CalDAV (Nextcloud, Radicale, Fastmail, iCloud, Baïkal, …)

## Setup

| Field | What to enter |
|---|---|
| Server URL | The CalDAV root. For Nextcloud this is `https://<your-server>/remote.php/dav`. It must start with `https://` and must not contain a username or password. |
| Username | The account that owns the shared list. A dedicated household account that shares the list with everyone works well. |
| Password | An **app password**, where your service offers one: Nextcloud under *Settings → Security*; iCloud and Fastmail in their account security settings. It is never logged. |

After you connect, pick the lists to show. A single list, or lists with "family" in their name, are preselected.

**Phones:** assignees are stored as task tags (`CATEGORIES`). In Tasks.org (with DAVx5), a filter such as *"my list OR tag = Owen"* gives each person a "My tasks" view that includes everything assigned to them.

## What can be stored

| Feature | Support |
|---|---|
| Assignees | ✅ tags on the task, visible to other apps |
| Priority | ✅ `PRIORITY` 1 / 5 / 9 (high / medium / low, the Tasks.org convention) |
| Repeat | ✅ `RRULE` (see below) |
| Due time | ✅ |
| Subtasks | shown as subtasks (`RELATED-TO`) |
| Simultaneous edits | ✅ detected (see below) |

## How your data is protected

- **Only edited lines change.** Tasks are edited line by line in their raw iCalendar form, and everything Family Tasks didn't change is kept exactly as it was. That includes other apps' private properties, subtask links, reminders, repeat rules and tags.
  - Every edit updates `DTSTAMP`, `LAST-MODIFIED` and `SEQUENCE`, as the standard requires.
  - One caveat: line endings are always written as CRLF, the standard form.
- **Simultaneous edits aren't lost.** Writes use `If-Match` with the task's ETag. If a phone changed the task in the meantime, Family Tasks re-reads it, applies your change on top and tries once more. If that also collides, the action fails with "changed elsewhere at the same time" rather than overwriting.
- **Efficient sync.** Family Tasks uses WebDAV `sync-collection` (sync tokens), and falls back to the collection's ctag. It refreshes immediately after its own changes.
- **Dates.**
  - Times use your Home Assistant time zone (`TZID`), with a `VTIMEZONE` added when needed.
  - All-day due dates stay date-only (`VALUE=DATE`).
- **Credentials.** The password is sent only in the `Authorization` header. Logs and diagnostics never contain it, the server URL or list paths. The setup form rejects URLs that contain credentials.
- **The password stays with your server.** Family Tasks only sends requests, and so the password, to the server you entered: same scheme (`https`) and port, and the same host or another host under the same parent domain (iCloud, for example, moves each account to its own `pNN-caldav.icloud.com`). If the server points anywhere else, the request is refused. Server responses are limited to 20 MB.

## Repeating tasks

Family Tasks does exactly what Tasks.org does (checked against its source code, November 2026). Completing a repeating task **moves the same task to its next date**; no completed copy is created.

- **The task moves:** the due date moves to the next occurrence, counted from the old due date (or from now if there was none). The start date and any fixed-time reminders move by the same amount.
- **Counted repeats** (`COUNT`) count down. When none are left, or the `UNTIL` date has passed, the task is completed normally.
- **Not marked completed:** the completed markers are removed rather than set, matching Tasks.org.
- **The event:** `family_tasks_task_completed` fires with `recurring: true`.
- **Rules that never repeat:** a rule with no next date (for example "every 30 February") completes the task normally. Family Tasks gives up looking after a quarter of a second, so such a rule can't stall Home Assistant.

This matters because Tasks.org **won't** advance a repeating task that another app marked completed; it just shows it as done forever.

Tasks.org's "repeat after completion" setting is stored only on each phone, and is never synced, so Home Assistant always repeats from the due date.

## Apps that work with your lists

Home Assistant and your other task apps all read and write the same tasks on your CalDAV server. An app that saves a task without the parts it doesn't understand removes them for everyone. Most of the time that's harmless, but repeating tasks are the exception.

| App | Tasks, people, due dates | Repeating tasks | Tested |
|---|---|---|---|
| [Tasks.org](https://tasks.org) (Android) | ✅ | ✅ moves to the next date when completed, like Home Assistant does | November 2026 |
| [Nextcloud Tasks](https://play.google.com/store/apps/details?id=com.nextcloud.tasks) (Android) | ✅ due times lose their time zone; Home Assistant reads them in its own | ❌ **removes the repeat rule** when you complete a repeating task, and marks it done | November 2026 |

> [!WARNING]
> **The Nextcloud Tasks Android app doesn't support repeating tasks. This is a limitation of that app, not of Family Tasks.** When it saves a repeating task, it writes the task back without its repeat rule (`RRULE`). The rule is then gone from the server for every app, so neither Home Assistant nor Tasks.org can move the task to its next date again. Use Tasks.org, or Home Assistant itself, to complete repeating tasks. To fix a task that lost its repeat, set the repeat again in the card.

Other apps haven't been tested yet. Any app that doesn't support repeating tasks may do the same. If you try one, open an issue on GitHub with what you found and we'll add it here.

## Technical notes

Family Tasks talks WebDAV directly through Home Assistant's own HTTP client, instead of using the `caldav` Python library. There are two reasons:
- It needs exact control over ETags, sync tokens and raw task data.
- It avoids a known problem where a custom integration that pins `caldav` breaks Home Assistant's built-in CalDAV integration.

Its only dependency is `icalendar>=6.1.0`, which Home Assistant already ships.
