# ADR-0002: The chat asks for new messages every 4 seconds, no WebSockets

**Status:** Accepted (#35, 2026-11-17)

## Context
An employer and an accepted worker need to write to each other. Live updates usually mean
WebSockets, which in Django need Channels, an ASGI server and Redis: a new process and a new
service on a free plan that has neither.

## Decision
An open chat page asks the server every 4 seconds (HTMX polling) whether there is anything new.
"Nothing new" is an empty answer with status 204, so a quiet chat renders no page. When
something is new, the server sends the page and HTMX swaps in the messages (ADR-0001).

## Consequences
- No new process or service; the chat is tested like any other page.
- A message arrives up to 4 seconds late; each open chat sends a request every 4 seconds.
- The chat sends no notifications, so the phone number stays (contacts.md D1).
- WebSockets stay a stretch goal (#54).

## Applied in
- [chat.md D11](../specs/chat.md#decisions): ask, and get "nothing new" as an empty 204
- [chat.md D12](../specs/chat.md#decisions): only a chat that can still be written in asks
- [chat.md D13](../specs/chat.md#decisions): every 4 seconds
- [chat.md D9](../specs/chat.md#decisions): the phone stays
