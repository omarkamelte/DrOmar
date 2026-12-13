# Reusable motion patterns

| Situation | Starting pattern | Avoid |
|---|---|---|
| Status change | 120–180 ms local feedback; announce actual result | Moving a card before confirmation |
| Details | 180–260 ms restrained entrance | Hiding interactive content |
| Live dashboard | Timestamp and optional brief highlight | Repeated entrances or fake values |
| Reorder | 180–260 ms position continuity, immediate semantic order | Pointer-only interaction |
| Error | Immediate text and predictable focus | Shake-only feedback |
| Marketing reveal | 350–550 ms once, content available without JS | Infinite decorative animation |

Test keyboard, touch, mouse, mobile, desktop, RTL/LTR where applicable, reduced motion, slow network, failure, rapid retries, concurrent updates, contrast and focus. Prefer scoped styles, stable keys and cancelable transitions. Keep displayed facts server-confirmed.
