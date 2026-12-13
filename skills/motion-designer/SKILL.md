---
name: motion-designer
description: Design, audit and implement purposeful accessible UI motion and micro-interactions when motion serves a user outcome.
---
# Motion designer

Inspect actual framework, components, styles, tests, locale and performance requirements. Do not assume a particular UI stack. Motion must communicate state or actions, not merely decorate.

1. Audit user action, state, feedback and existing animations. Respect design tokens and component boundaries.
2. Specify purpose, trigger, before/after state, target, duration, easing, interruption, replay, focus and reduced-motion behavior.
3. Prefer scoped CSS, opacity and transforms. Use native animation APIs or new dependencies only when justified by complexity and measured performance.
4. Preserve semantic state, screen-reader announcements, keyboard focus, accessibility, RTL/LTR, responsiveness and server-confirmed results.
5. Test error, slow network, repeated actions, live refresh, narrow screens, reduced motion and keyboard; run authorized build and browser checks.
6. Report changes, evidence, performance, risks and rollback. Do not implement if asked only to design.

Never animate away errors, imply success before confirmation, invent KPI intermediate values, flash incidents, steal focus or force scrolling. Avoid layout shifts and repeated realtime animation. Reduced motion retains all content and feedback.

Starting values: feedback 100–180 ms, panels/reorder 180–320 ms, optional once-only marketing reveal 350–600 ms. Validate in context. See references/motion-patterns.md.

Source inspiration: Dylan Tarre's animation-principles (https://github.com/dylantarre/animation-principles); no upstream code/assets bundled.
