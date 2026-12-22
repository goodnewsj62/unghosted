# Frontend

Not started. The first screen comes with the Need Attention queue.

**Planned:** React and TypeScript, with API types generated from the backend.

```
src/
  features/     attention, jobs, leads, applications, tracking, settings
  components/   drawer, popup, card, badge, keyboard shortcuts
  api/          generated types and client
```

## Design goals

- One screen shows everything that needs a decision.
- Each card can be understood at a glance and has one recommended action.
- Details open in a drawer, without leaving the queue.
- A large popup shows exactly what will be sent or submitted. The person does the sending.
- Every common action has a keyboard shortcut.
