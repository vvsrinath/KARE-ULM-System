# Architecture

The lab server owns local data and runs the Express API and MongoDB database. The React PWA uses only server APIs for live operations. Student PCs never connect directly to MongoDB.

```text
React PWA -> HTTPS -> Express API -> MongoDB
                                  -> approved Windows management connector
Lab API -> authenticated HTTPS/mTLS -> peer lab API
```

Phase 0 establishes the web and API bootstraps and shared contracts only. Authentication, databases, Windows commands, Socket.IO, and peer sync are later phases.
