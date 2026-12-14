# Security Model

UniLab Access uses the backend as the authority for identity, permissions, schedules, session expiry, Force Mode policies, and audit events.

The React PWA is not a Windows security boundary. It cannot prevent browser closure, block DevTools/inspect, or enforce application restrictions. Browser-side fullscreen is only a UX hint; real kiosk/full-screen lockdown, DevTools disablement, close prevention, and auto-relaunch require approved Windows/Chrome managed policies (for example Assigned Access, Chrome policy, Task Scheduler) configured by university IT.

Requested Force Mode state is separate from confirmed enforcement state. Every policy change requires server-side authorization, an audit event, and device acknowledgement before the UI may report that enforcement is active.

Only Super Admin and authorized Faculty (per lab scope) may control Force Mode and managed-device policy actions. Students never control computer assignment or kiosk policy. Session end/auto-cut is driven by backend session state and an approved Windows device agent/action, not by trusted browser JavaScript alone.

