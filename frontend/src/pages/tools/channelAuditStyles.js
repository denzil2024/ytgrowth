/* Styles for /tools/youtube-channel-audit.

   A port of the Vendli seller dashboard (vendli frontend/src/pages/dashboard
   Overview.css + Mission.css): same selectors, spacing, type scale, shadows
   and breakpoints. Only the token values change, to ytgrowth's own:
     Vendli purple  -> ytgrowth red      #e5302a / #c22b25
     Vendli green   -> ytgrowth green    #16a34a / #4ade80
     Vendli cream   -> ytgrowth cream    #f6f4ef
     Vendli cloud   -> ytgrowth paper    #faf9f6
     Vendli lilac   -> red tint          rgba(229,48,42,0.07)
     Vendli mint    -> green tint        rgba(22,163,74,0.12)
     purple shadows -> ink shadows       rgba(20,19,15,...)
     DM Sans / Space Grotesk -> Plus Jakarta Sans
   Scoped under .ov so nothing leaks to the rest of the site. */

export const CHANNEL_AUDIT_CSS = `
.ov {
  --ov-purple: #e5302a;
  --ov-purple-dark: #c22b25;
  --ov-purple-light: rgba(229, 48, 42, 0.32);
  --ov-green: #16a34a;
  --ov-green-dark: #16a34a;
  --ov-green-light: #4ade80;
  --ov-gold: #e6b35c;
  --ov-ink: #14130f;
  --ov-ink-deep: #14130f;
  --ov-body: #5c574e;
  --ov-muted: #8a8378;
  --ov-muted-dark: rgba(255, 255, 255, 0.62);
  --ov-line: #d6d1c7;
  --ov-line-soft: #ebe7df;

  --ov-cream: #f6f4ef;
  --ov-lilac: rgba(229, 48, 42, 0.07);
  --ov-lilac-line: rgba(229, 48, 42, 0.2);
  --ov-mint: rgba(22, 163, 74, 0.12);
  --ov-mint-line: rgba(22, 163, 74, 0.28);
  --ov-cloud: #faf9f6;
  --ov-tile: #efece4;

  --ov-shadow-sm: 3px 3px 0 rgba(20, 19, 15, 0.06), 0 1px 3px rgba(20, 19, 15, 0.08);
  --ov-shadow-md: 5px 5px 0 rgba(20, 19, 15, 0.07), 0 2px 6px rgba(20, 19, 15, 0.1);
  --ov-shadow-lg: 8px 8px 0 rgba(20, 19, 15, 0.09), 0 12px 26px -10px rgba(20, 19, 15, 0.22);

  --ov-head: 'Plus Jakarta Sans', system-ui, -apple-system, 'Segoe UI', Roboto, Arial, sans-serif;
  --ov-display: 'Plus Jakarta Sans', system-ui, sans-serif;

  --ov-2xs: 0.75rem;
  --ov-xs: 0.8125rem;
  --ov-sm: 0.9375rem;
  --ov-base: 1.0625rem;
  --ov-md: 1.1875rem;
  --ov-lg: 1.5rem;
  --ov-xl: 2rem;
  --ov-2xl: 2.5rem;

  font-family: var(--ov-head);
  font-size: var(--ov-base);
  line-height: 1.62;
  color: var(--ov-ink);
  background: var(--ov-cloud);
  -webkit-font-smoothing: antialiased;
}
.ov *, .ov *::before, .ov *::after { box-sizing: border-box; }
.ov h1, .ov h2, .ov h3, .ov p, .ov ol, .ov ul, .ov dl, .ov dd { margin: 0; padding: 0; }
.ov .sr-only { position: absolute; width: 1px; height: 1px; margin: -1px; padding: 0; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; border: 0; }

/* ---------- The greeting band ---------- */
.ov .ov-top { position: relative; background: var(--ov-cream); padding: 2.75rem 0 2.5rem; overflow: hidden; }
.ov .ov-top::before { content: ''; position: absolute; inset: 0; background: radial-gradient(ellipse 45% 90% at 85% 30%, rgba(229, 48, 42, 0.08), transparent 70%); pointer-events: none; }
.ov .ov-top.is-sub { border-top: 1px solid var(--ov-line-soft); }
.ov .ov-wrap { position: relative; max-width: 1200px; margin: 0 auto; padding-inline: 2rem; }
.ov .ov-eyebrow { display: block; font-family: var(--ov-head); font-size: var(--ov-2xs); font-weight: 800; letter-spacing: 0.12em; text-transform: uppercase; color: var(--ov-purple); margin-bottom: 0.55rem; }
.ov .ov-title { margin: 0; font-family: var(--ov-display); font-size: clamp(1.9rem, 4vw, 2.6rem); font-weight: 700; line-height: 1.08; letter-spacing: -0.025em; color: var(--ov-ink); max-width: 22ch; }
.ov .ov-hl { position: relative; z-index: 0; color: var(--ov-ink); white-space: nowrap; }
.ov .ov-hl::after { content: ''; position: absolute; left: -0.03em; right: -0.03em; bottom: 0.02em; height: 0.22em; background: var(--ov-purple); z-index: -1; }
.ov .ov-lede { margin: 0.9rem 0 0; max-width: 58ch; font-size: var(--ov-base); color: var(--ov-body); }

/* Search: the store card's URL field and button, on one line. */
.ov .ov-search { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 0.6rem; margin-top: 1.5rem; max-width: 640px; }
.ov .ov-input { width: 100%; min-height: 52px; padding: 0.7rem 0.95rem; font-family: var(--ov-head); font-size: var(--ov-base); font-weight: 600; color: var(--ov-ink); background: #fff; border: 1px solid var(--ov-line); box-shadow: var(--ov-shadow-sm); outline: none; transition: border-color 0.18s ease; }
.ov .ov-input::placeholder { color: var(--ov-muted); font-weight: 500; }
.ov .ov-input:focus { border-color: var(--ov-ink); }
.ov .ov-tools { display: flex; align-items: center; flex-wrap: wrap; gap: 0.5rem; margin-top: 0.85rem; font-size: var(--ov-xs); color: var(--ov-muted); font-weight: 600; }
.ov .ov-chip { min-height: 36px; padding: 0.35rem 0.75rem; font-family: var(--ov-display); font-size: var(--ov-xs); font-weight: 700; color: var(--ov-ink); background: #fff; border: 1.5px solid var(--ov-line); cursor: pointer; transition: border-color 0.18s ease; }
.ov .ov-chip:hover:not(:disabled) { border-color: var(--ov-purple); }
.ov .ov-select { min-height: 36px; padding: 0.35rem 2rem 0.35rem 0.75rem; font-family: var(--ov-display); font-size: var(--ov-xs); font-weight: 700; color: var(--ov-ink); background-color: #fff; border: 1.5px solid var(--ov-line); outline: none; cursor: pointer; -webkit-appearance: none; appearance: none;
  background-image: linear-gradient(45deg, transparent 50%, var(--ov-body) 50%), linear-gradient(135deg, var(--ov-body) 50%, transparent 50%); background-position: calc(100% - 15px) 52%, calc(100% - 10px) 52%; background-size: 5px 5px; background-repeat: no-repeat; }
.ov .ov-sepv { width: 1px; height: 20px; background: var(--ov-line); margin: 0 0.25rem; }

/* ---------- Body ---------- */
.ov .ov-body { padding: 2.25rem 0 3.5rem; }
.ov .ov-grid { display: grid; grid-template-columns: minmax(0, 1fr) 352px; gap: 1.5rem; align-items: start; }
.ov .ov-col, .ov .ov-rail { display: flex; flex-direction: column; gap: 1.5rem; min-width: 0; }

.ov .ov-card { background: #fff; border: 1px solid var(--ov-line); box-shadow: var(--ov-shadow-md); }
.ov .ov-card-pad { padding: 1.5rem; }
.ov .ov-head { display: flex; align-items: flex-end; justify-content: space-between; gap: 1rem; margin-bottom: 1.25rem; }
.ov .ov-head h2 { margin: 0; font-family: var(--ov-display); font-size: var(--ov-lg); font-weight: 700; letter-spacing: -0.02em; line-height: 1.15; color: var(--ov-ink); }
.ov .ov-head p { margin: 0.3rem 0 0; font-size: var(--ov-sm); color: var(--ov-muted); }
.ov .ov-head-note { font-size: var(--ov-2xs); font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; color: var(--ov-muted); white-space: nowrap; }
.ov .ov-link { font-size: var(--ov-sm); font-weight: 700; color: var(--ov-purple); text-decoration: none; white-space: nowrap; border-bottom: 2px solid transparent; transition: border-color 0.18s ease; }
.ov .ov-link:hover { border-bottom-color: var(--ov-purple-light); }
.ov .ov-copy { font-size: var(--ov-sm); color: var(--ov-body); line-height: 1.6; }
.ov .ov-copy + .ov-copy { margin-top: 0.75rem; }
.ov .ov-copy a { color: var(--ov-purple); font-weight: 700; text-decoration: none; border-bottom: 2px solid transparent; }
.ov .ov-copy a:hover { border-bottom-color: var(--ov-purple-light); }

/* ---------- Tasks ---------- */
.ov .ov-tasks-list { list-style: none; margin: 0; padding: 0; }
.ov .ov-task { display: grid; grid-template-columns: 2.6rem minmax(0, 1fr) auto; gap: 0 1.25rem; align-items: start; padding: 1.15rem 0; border-top: 1px solid var(--ov-line-soft); transition: background 0.18s ease; }
.ov .ov-task:first-child { border-top: 0; padding-top: 0; }
.ov .ov-task:hover { background: #fcfbf8; }
.ov .ov-task.is-plain { grid-template-columns: 2.6rem minmax(0, 1fr); }
.ov .ov-task-n { font-family: var(--ov-display); font-size: var(--ov-xl); font-weight: 700; line-height: 1; letter-spacing: -0.02em; color: transparent; -webkit-text-stroke: 1.5px rgba(20, 19, 15, 0.28); font-variant-numeric: tabular-nums; user-select: none; margin-top: -0.12em; }
.ov .ov-task.is-money .ov-task-n { -webkit-text-stroke-color: var(--ov-green); }
.ov .ov-task.is-stop .ov-task-n { -webkit-text-stroke-color: var(--ov-ink); }
.ov .ov-task-main { min-width: 0; }
.ov .ov-task-row { display: flex; align-items: center; gap: 0.6rem; flex-wrap: wrap; }
.ov .ov-task-do { margin: 0; font-family: var(--ov-head); font-size: var(--ov-md); font-weight: 700; letter-spacing: -0.015em; line-height: 1.25; color: var(--ov-ink); }
.ov .ov-task-why { margin: 0.2rem 0 0; font-size: var(--ov-sm); color: var(--ov-body); line-height: 1.5; }
.ov .ov-task-meta { margin: 0.5rem 0 0; display: flex; align-items: baseline; gap: 0.5rem; font-size: var(--ov-xs); color: var(--ov-muted); min-width: 0; }
.ov .ov-task-prod { font-weight: 600; color: var(--ov-body); }
.ov .ov-sep { width: 3px; height: 3px; border-radius: 50%; background: currentColor; opacity: 0.4; flex: none; align-self: center; }

.ov .ov-pill { font-size: var(--ov-2xs); font-weight: 800; letter-spacing: 0.08em; text-transform: uppercase; padding: 0.2rem 0.6rem; border-radius: 999px; white-space: nowrap; background: var(--ov-line-soft); color: var(--ov-muted); }
.ov .ov-pill.is-money { background: var(--ov-mint); color: var(--ov-green-dark); }
.ov .ov-pill.is-go { background: var(--ov-lilac); color: var(--ov-purple-dark); }
.ov .ov-pill.is-stop { background: var(--ov-lilac); color: var(--ov-purple-dark); }

.ov .ov-task-end { display: flex; align-items: center; gap: 1.1rem; align-self: center; }
.ov .ov-amt { text-align: right; line-height: 1.1; }
.ov .ov-amt-k { display: block; font-size: var(--ov-2xs); font-weight: 600; letter-spacing: 0.04em; color: var(--ov-muted); margin-bottom: 0.1rem; }
.ov .ov-amt-v { font-family: var(--ov-head); font-size: var(--ov-lg); font-weight: 700; letter-spacing: -0.02em; font-variant-numeric: tabular-nums; color: var(--ov-green-dark); white-space: nowrap; }
.ov .ov-amt-v small { font-size: var(--ov-xs); font-weight: 700; color: var(--ov-green-dark); margin-right: 0.25rem; }

.ov .ov-go { white-space: nowrap; display: inline-flex; align-items: center; gap: 0.4rem; padding: 0.55rem 1.1rem; font-family: var(--ov-head); font-size: var(--ov-sm); font-weight: 700; text-decoration: none; color: var(--ov-ink); background: #fff; border: 1.5px solid var(--ov-line); box-shadow: var(--ov-shadow-sm); cursor: pointer; transition: transform 0.16s ease, box-shadow 0.18s ease, background 0.16s ease, color 0.16s ease, border-color 0.16s ease; }
.ov .ov-go:hover { background: var(--ov-purple); border-color: var(--ov-purple); color: #fff; transform: translate(-1px, -1px); box-shadow: var(--ov-shadow-md); }
.ov .ov-go svg { width: 14px; height: 14px; flex: none; }

.ov .ov-tasks-foot { display: flex; align-items: center; justify-content: space-between; gap: 1rem; margin-top: 0.25rem; padding-top: 1.1rem; border-top: 1px solid var(--ov-line-soft); font-size: var(--ov-sm); color: var(--ov-muted); }
.ov .ov-tasks-foot strong { font-weight: 700; color: var(--ov-ink); }

/* ---------- caught up ---------- */
.ov .ov-clear { text-align: center; padding: 2.75rem 2rem; background: var(--ov-mint); border: 1px solid var(--ov-mint-line); box-shadow: var(--ov-shadow-md); }
.ov .ov-clear h2 { margin: 0 0 0.6rem; font-family: var(--ov-display); font-size: var(--ov-xl); font-weight: 700; letter-spacing: -0.025em; color: var(--ov-ink); }
.ov .ov-clear p { margin: 0 auto 1.5rem; max-width: 38ch; font-size: var(--ov-base); color: var(--ov-body); }

.ov .ov-btn { display: inline-flex; align-items: center; justify-content: center; gap: 0.5rem; white-space: nowrap; min-height: 48px; padding: 0.8rem 1.5rem; font-family: var(--ov-head); font-size: var(--ov-sm); font-weight: 700; text-decoration: none; cursor: pointer; border: 1.5px solid transparent; background: var(--ov-purple); color: #fff; box-shadow: var(--ov-shadow-sm); transition: transform 0.16s ease, box-shadow 0.18s ease, background 0.16s ease; }
.ov .ov-btn:hover:not(:disabled) { background: var(--ov-purple-dark); transform: translate(-1px, -1px); box-shadow: var(--ov-shadow-md); }
.ov .ov-btn:disabled { background: var(--ov-tile); color: var(--ov-muted); cursor: not-allowed; box-shadow: none; }
.ov .ov-btn.is-ghost { background: #fff; color: var(--ov-ink); border-color: var(--ov-line); }
.ov .ov-btn.is-ghost:hover { background: #fff; border-color: var(--ov-purple); color: var(--ov-purple); }
.ov .ov-btn svg { width: 15px; height: 15px; flex: none; }

/* ---------- The money card ---------- */
.ov .ov-money { position: relative; background: var(--ov-ink-deep); box-shadow: var(--ov-shadow-lg); padding: 1.5rem; overflow: hidden; color: #fff; }
.ov .ov-money::before { content: ''; position: absolute; inset: 0; background: radial-gradient(ellipse 80% 70% at 85% 15%, rgba(229, 48, 42, 0.32), transparent 72%); pointer-events: none; }
.ov .ov-money > * { position: relative; }
.ov .ov-money-k { font-size: var(--ov-2xs); font-weight: 800; letter-spacing: 0.12em; text-transform: uppercase; color: var(--ov-purple-light); }
.ov .ov-money-k { color: rgba(255, 255, 255, 0.7); }
.ov .ov-money-row { display: flex; align-items: center; justify-content: space-between; gap: 1rem; }
.ov .ov-money-v { margin: 0.5rem 0 0; font-family: var(--ov-display); font-size: var(--ov-2xl); font-weight: 700; letter-spacing: -0.03em; line-height: 1; color: var(--ov-green-light); font-variant-numeric: tabular-nums; }
.ov .ov-money-v small { font-size: var(--ov-md); font-weight: 700; margin-left: 0.3rem; color: var(--ov-muted-dark); }
.ov .ov-money-sub { margin: 0.5rem 0 0; font-size: var(--ov-xs); color: var(--ov-muted-dark); }
.ov .ov-money-split { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; margin: 1.25rem 0 0; padding-top: 1.1rem; border-top: 1px solid rgba(255, 255, 255, 0.14); }
.ov .ov-money-split dt { font-size: var(--ov-2xs); color: var(--ov-muted-dark); margin-bottom: 0.2rem; }
.ov .ov-money-split dd { margin: 0; font-size: var(--ov-base); font-weight: 700; color: #fff; font-variant-numeric: tabular-nums; }

/* ---------- Store card ---------- */
.ov .ov-store { background: var(--ov-lilac); border: 1px solid var(--ov-lilac-line); box-shadow: var(--ov-shadow-md); padding: 1.5rem; }
.ov .ov-store-k { font-size: var(--ov-2xs); font-weight: 800; letter-spacing: 0.12em; text-transform: uppercase; color: var(--ov-purple); }
.ov .ov-store-url { margin: 0.6rem 0 1rem; padding: 0.7rem 0.85rem; background: #fff; border: 1px solid var(--ov-lilac-line); font-size: var(--ov-sm); font-weight: 600; color: var(--ov-ink); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.ov .ov-store-acts { display: grid; grid-template-columns: 1fr auto; gap: 0.6rem; }
.ov .ov-store-copy { font-size: var(--ov-sm); color: var(--ov-body); line-height: 1.55; margin: 0.6rem 0 1rem; }

/* ---------- Stages ---------- */
.ov .ov-stages { background: #fff; border: 1px solid var(--ov-line); box-shadow: var(--ov-shadow-md); padding: 1.5rem; }
.ov .ov-bar { display: flex; height: 12px; margin-bottom: 1.25rem; overflow: hidden; background: var(--ov-line-soft); }
.ov .ov-bar-seg { height: 100%; transition: width 0.3s ease; }
.ov .ov-stage-list { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.75rem; }
.ov .ov-stage { display: grid; grid-template-columns: 10px minmax(0, 1fr) auto; align-items: center; gap: 0.75rem; }
.ov .ov-stage-key { width: 10px; height: 10px; flex: none; }
.ov .ov-stage-l { font-size: var(--ov-sm); font-weight: 600; color: var(--ov-ink); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.ov .ov-stage-n { font-size: var(--ov-sm); font-weight: 700; color: var(--ov-ink); font-variant-numeric: tabular-nums; white-space: nowrap; }
.ov .ov-stage.is-zero .ov-stage-l, .ov .ov-stage.is-zero .ov-stage-n { color: var(--ov-muted); font-weight: 600; }
.ov .ov-stage.is-zero .ov-stage-key { opacity: 0.35; }
.ov .ov-stage-note { grid-column: 2 / -1; margin-top: -0.45rem; font-size: var(--ov-xs); color: var(--ov-muted); line-height: 1.45; }
.ov .ov-stages-foot { display: flex; align-items: center; justify-content: space-between; gap: 1rem; margin-top: 1.25rem; padding-top: 1.1rem; border-top: 1px solid var(--ov-line-soft); font-size: var(--ov-sm); }
.ov .ov-stages-foot strong { font-weight: 700; color: var(--ov-ink); }
.ov .ov-scale { display: flex; justify-content: space-between; margin: -0.85rem 0 1.25rem; font-size: var(--ov-2xs); font-weight: 700; color: var(--ov-muted); font-variant-numeric: tabular-nums; }

.ov .ov-err { margin-top: 1rem; padding: 0.85rem 1rem; background: var(--ov-lilac); border: 1px solid var(--ov-lilac-line); font-size: var(--ov-sm); font-weight: 600; color: var(--ov-purple-dark); max-width: 640px; }

/* ============ Mission.css ============ */
.ov .ms-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 1rem; margin-bottom: 1rem; }
.ov .ms-head h2 { margin: 0; font-family: var(--ov-display); font-size: var(--ov-lg); font-weight: 700; letter-spacing: -0.02em; line-height: 1.15; }
.ov .ms-head p { margin: 0.3rem 0 0; font-size: var(--ov-sm); color: var(--ov-muted); }
.ov .ms-btn { display: inline-flex; align-items: center; justify-content: center; gap: 0.5rem; min-height: 44px; padding: 0.6rem 1.15rem; font-family: var(--ov-display); font-size: var(--ov-sm); font-weight: 700; color: #fff; background: var(--ov-purple); border: 1.5px solid var(--ov-purple-dark); white-space: nowrap; flex: none; cursor: pointer; text-decoration: none; transition: background 0.18s ease, transform 0.18s ease, box-shadow 0.18s ease; }
.ov .ms-btn:hover:not(:disabled) { background: var(--ov-purple-dark); transform: translate(-1px, -1px); box-shadow: var(--ov-shadow-md); }
.ov .ms-btn:focus-visible, .ov .ms-tick:focus-visible, .ov .ws-link:focus-visible, .ov .ov-go:focus-visible, .ov .ov-btn:focus-visible { outline: 3px solid var(--ov-ink); outline-offset: 2px; }
.ov .ms-btn svg { width: 16px; height: 16px; flex: none; }
.ov .ms-count { margin: 0; flex: none; font-family: var(--ov-display); font-size: var(--ov-lg); font-weight: 700; line-height: 1; color: var(--ov-muted); font-variant-numeric: tabular-nums; }
.ov .ms-count strong { font-size: var(--ov-xl); color: var(--ov-ink); }
.ov .ms-bar { height: 8px; margin-bottom: 1.1rem; background: var(--ov-line-soft); overflow: hidden; }
.ov .ms-bar span { display: block; height: 100%; background: var(--ov-green); transition: width 0.3s ease; }
.ov .ms-steps { list-style: none; margin: 0; padding: 0; }
.ov .ms-step { display: flex; align-items: center; gap: 0.85rem; padding: 0.75rem 0; border-top: 1px solid var(--ov-line-soft); }
.ov .ms-step:first-child { border-top: 0; }
.ov .ms-mark { display: grid; place-items: center; flex: none; width: 28px; height: 28px; border: 2px solid var(--ov-line); background: #fff; color: #fff; }
.ov .ms-mark svg { width: 16px; height: 16px; }
.ov .ms-step.is-done .ms-mark { background: var(--ov-green); border-color: var(--ov-green); }
.ov .ms-step.is-next .ms-mark { border-color: var(--ov-purple); }
.ov .ms-step.is-locked .ms-mark { color: var(--ov-muted); }
.ov .ms-step-main { display: flex; flex-direction: column; min-width: 0; flex: 1; }
.ov .ms-step-title { font-family: var(--ov-display); font-size: var(--ov-base); font-weight: 700; line-height: 1.3; }
.ov .ms-step-note { font-size: var(--ov-sm); color: var(--ov-muted); line-height: 1.4; }
.ov .ms-tick { flex: none; min-height: 44px; min-width: 64px; padding: 0.45rem 0.85rem; display: inline-flex; align-items: center; justify-content: center; font-family: var(--ov-display); font-size: var(--ov-xs); font-weight: 700; color: var(--ov-ink); background: #fff; border: 1.5px solid var(--ov-line); text-decoration: none; font-variant-numeric: tabular-nums; }
.ov a.ms-tick:hover { border-color: var(--ov-purple); }
.ov .ms-tick.is-on { color: var(--ov-green-dark); background: var(--ov-mint); border-color: var(--ov-mint-line); }
.ov .ms-tick.is-low { color: var(--ov-purple-dark); background: var(--ov-lilac); border-color: var(--ov-lilac-line); }
.ov .ms-foot { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0.75rem 1rem; margin-top: 1rem; padding-top: 1rem; border-top: 1px solid var(--ov-line); }
.ov .ms-next-k { font-size: var(--ov-2xs); font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; color: var(--ov-muted); }

/* ---------- Today's products: the 3-column grid ---------- */
.ov .tp-list { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1rem; }
.ov .tp-item { display: flex; flex-direction: column; min-width: 0; background: #fff; border: 1px solid var(--ov-line); box-shadow: var(--ov-shadow-sm); scroll-margin-top: 96px; }
.ov .tp-img { aspect-ratio: 1 / 1; background: var(--ov-cloud); overflow: hidden; border-bottom: 1px solid var(--ov-line-soft); }
.ov .tp-img img { display: block; width: 100%; height: 100%; object-fit: cover; }
.ov .tp-img.is-video { aspect-ratio: auto; height: 150px; }
/* A figure in place of a product photo. */
.ov .tp-fig { aspect-ratio: auto; min-height: 150px; padding: 1rem; display: flex; flex-direction: column; justify-content: space-between; gap: 0.75rem; background: var(--ov-cream); }
.ov .tp-fig-top { display: flex; align-items: flex-start; justify-content: space-between; gap: 0.5rem; }
.ov .tp-fig-ico { display: grid; place-items: center; width: 34px; height: 34px; background: #fff; border: 1px solid var(--ov-line-soft); color: var(--ov-ink); }
.ov .tp-fig-ico svg { width: 17px; height: 17px; }
.ov .tp-fig-v { font-family: var(--ov-display); font-size: var(--ov-2xl); font-weight: 700; letter-spacing: -0.03em; line-height: 1; font-variant-numeric: tabular-nums; }
.ov .tp-fig-v small { letter-spacing: 0; font-size: var(--ov-sm); font-weight: 700; color: var(--ov-muted); margin-left: 0.2rem; }
.ov .tp-main { min-width: 0; display: flex; flex-direction: column; gap: 0.6rem; flex: 1; padding: 1rem; }
.ov .tp-name { margin: 0; font-family: var(--ov-display); font-size: var(--ov-sm); font-weight: 700; line-height: 1.3; }
.ov .tp-name.is-clamp { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.ov .tp-money { margin: 0; display: grid; gap: 0.35rem; }
.ov .tp-money div { display: flex; justify-content: space-between; align-items: baseline; gap: 0.5rem; }
.ov .tp-money dt { font-size: var(--ov-xs); color: var(--ov-muted); }
.ov .tp-money dd { margin: 0; font-family: var(--ov-display); font-size: var(--ov-sm); font-weight: 700; white-space: nowrap; font-variant-numeric: tabular-nums; }
.ov .tp-money dd.is-keep { color: var(--ov-green-dark); }
.ov .tp-money dd.is-low { color: var(--ov-purple-dark); }
.ov .tp-fix { font-size: var(--ov-xs); color: var(--ov-body); line-height: 1.5; }
.ov .ov-pill.is-fair { background: rgba(230, 179, 92, 0.22); color: var(--ov-ink); }
.ov .tp-tip { display: flex; gap: 0.5rem; align-items: flex-start; padding: 0.65rem 0.75rem; background: var(--ov-cream); font-size: var(--ov-xs); color: var(--ov-body); line-height: 1.5; }
.ov .tp-tip svg { width: 15px; height: 15px; flex: none; margin-top: 0.1rem; color: var(--ov-muted); }
.ov .fx-eq { display: flex; align-items: stretch; gap: 0.5rem; }
.ov .fx-eq > i { align-self: center; font-style: normal; font-weight: 700; color: var(--ov-muted); }
.ov .fx-t { flex: 1; display: flex; flex-direction: column; gap: 0.35rem; padding: 0.85rem; background: var(--ov-cream); min-width: 0; }
.ov .fx-t span { font-size: var(--ov-2xs); font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase; color: var(--ov-muted); }
.ov .fx-t b { font-size: var(--ov-xl); font-weight: 700; letter-spacing: -0.03em; line-height: 1; font-variant-numeric: tabular-nums; }
.ov .fx-t.is-gain { background: var(--ov-mint); }
.ov .fx-t.is-gain b { color: var(--ov-green-dark); }
.ov .tp-btn { width: 100%; margin-top: auto; min-height: 44px; font-size: var(--ov-xs); padding-inline: 0.75rem; }
.ov .tp-note { margin: 0.9rem 0 0; font-size: var(--ov-xs); color: var(--ov-muted); }
.ov .tp-ghost { display: block; height: 14px; background: var(--ov-line-soft); }
.ov .tp-ghost.is-short { width: 60%; }

/* The meter inside a figure: your value, the benchmark tick. */
.ov .tp-meter { position: relative; height: 8px; background: rgba(20, 19, 15, 0.1); }
.ov .tp-meter > span { position: absolute; left: 0; top: 0; bottom: 0; }
.ov .tp-meter > i { position: absolute; top: -4px; bottom: -4px; width: 3px; margin-left: -1.5px; background: var(--ov-ink); }

/* ---------- Where to sell: link list ---------- */
.ov .ws-title { margin: 0; font-family: var(--ov-display); font-size: var(--ov-md); font-weight: 700; letter-spacing: -0.01em; }
.ov .ws-lede { margin: 0.4rem 0 0.9rem; font-size: var(--ov-sm); color: var(--ov-body); line-height: 1.5; }
.ov .ws-list { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.5rem; }
.ov .ws-link { display: flex; align-items: center; justify-content: space-between; gap: 0.75rem; min-height: 48px; padding: 0.6rem 0.85rem; font-family: var(--ov-display); font-size: var(--ov-sm); font-weight: 700; color: var(--ov-ink); text-decoration: none; background: #fff; border: 1px solid var(--ov-line); box-shadow: var(--ov-shadow-sm); transition: border-color 0.18s ease; }
.ov .ws-link:hover { border-color: var(--ov-purple); color: var(--ov-purple-dark); }
.ov .ws-link small { display: block; font-size: var(--ov-2xs); font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; color: var(--ov-muted); }
.ov .ws-link svg { width: 16px; height: 16px; flex: none; color: var(--ov-muted); }

/* ---------- FAQ rows ---------- */
.ov .fq-q { display: flex; align-items: center; justify-content: space-between; gap: 1rem; width: 100%; padding: 1rem 0; background: none; border: 0; border-top: 1px solid var(--ov-line-soft); cursor: pointer; text-align: left; font: inherit; color: inherit; }
.ov .fq-item:first-child .fq-q { border-top: 0; padding-top: 0; }
.ov .fq-q h3 { font-family: var(--ov-display); font-size: var(--ov-base); font-weight: 700; line-height: 1.35; }
.ov .fq-sign { display: grid; place-items: center; flex: none; width: 28px; height: 28px; border: 2px solid var(--ov-line); font-weight: 700; transition: transform 0.2s ease, border-color 0.2s ease; }
.ov .fq-item.is-open .fq-sign { transform: rotate(45deg); border-color: var(--ov-purple); color: var(--ov-purple); }
.ov .fq-a { display: grid; grid-template-rows: 0fr; transition: grid-template-rows 0.3s ease; }
.ov .fq-item.is-open .fq-a { grid-template-rows: 1fr; }
.ov .fq-a > div { overflow: hidden; }
.ov .fq-a p { padding-bottom: 1rem; font-size: var(--ov-sm); color: var(--ov-body); line-height: 1.65; max-width: 64ch; }

/* ---------- Page sections below the dashboard (same cards) ---------- */
.ov .ov-sec { padding: 3.5rem 0; border-top: 1px solid var(--ov-line-soft); }
.ov .ov-sec.is-cream { background: var(--ov-cream); }
.ov .ov-sec-head { margin-bottom: 1.5rem; max-width: 760px; }
.ov .ov-sec-head .ov-title { font-size: clamp(1.6rem, 3.2vw, 2.2rem); max-width: none; }
.ov .ov-g2 { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1.5rem; align-items: stretch; }
.ov .ov-faq { display: grid; grid-template-columns: 300px minmax(0, 1fr); gap: 2.5rem; align-items: start; }
.ov .ws-list.is-2 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.ov .ws-link.is-tall { align-items: flex-start; padding: 0.85rem 1rem; }
.ov .ws-link .ws-body { display: block; margin-top: 0.15rem; font-family: var(--ov-head); font-size: var(--ov-xs); font-weight: 500; color: var(--ov-body); line-height: 1.45; }
.ov .ov-avatar { width: 44px; height: 44px; border-radius: 50%; object-fit: cover; flex: none; border: 1px solid var(--ov-lilac-line); }
.ov .ov-foot-meta { display: flex; align-items: center; flex-wrap: wrap; gap: 0.75rem; margin-top: 1.25rem; font-size: var(--ov-2xs); font-weight: 600; color: var(--ov-muted); }
.ov .ov-spin { width: 20px; height: 20px; border: 3px solid var(--ov-line); border-top-color: var(--ov-purple); border-radius: 50%; animation: ovSpin 0.8s linear infinite; flex: none; }
@media (max-width: 1000px) {
  .ov .ov-faq { grid-template-columns: minmax(0, 1fr); gap: 1.25rem; }
  .ov .ov-grid.is-score-first .ov-rail { display: contents; }
  .ov .ov-grid.is-score-first .ov-rail > * { order: 1; }
  .ov .ov-grid.is-score-first .ov-rail > .ov-money { order: -1; }
}
@media (max-width: 860px) {
  .ov .tp-list.is-3 { grid-template-columns: minmax(0, 1fr); }
}
@media (max-width: 720px) {
  .ov .ov-sec { padding: 2.5rem 0; }
  .ov .ov-g2, .ov .ws-list.is-2 { grid-template-columns: minmax(0, 1fr); gap: 1rem; }
  .ov .ov-col, .ov .ov-rail { gap: 1rem; }
  .ov .ov-grid { gap: 1rem; }
}

.ov .ov-stages.is-fill { display: flex; flex-direction: column; }
.ov .ov-stages.is-fill .ov-stage-list { flex: 1; justify-content: space-between; }

@media (max-width: 720px) {
  .ov .ov-task-end.is-where { grid-column: 2; margin-top: 0.4rem; padding-top: 0; border-top: 0; }
  .ov .ov-task-end.is-where .ov-amt { display: flex; align-items: baseline; gap: 0.4rem; }
  .ov .ov-task-end.is-where .ov-amt-v { font-size: var(--ov-sm) !important; }
}

.ov .ms-foot > div { min-width: 0; }
.ov .ms-foot p { white-space: nowrap; }

@media (max-width: 1000px) and (min-width: 721px) {
  .ov .tp-list.is-checks { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 720px) {
  .ov .tp-item.is-row .tp-img.is-video { height: auto; }
}

@media (max-width: 720px) {
  .ov .ov-card > .ov-head { display: block; }
  .ov .ov-card > .ov-head > .ov-head-note { display: block; margin-top: 0.4rem; }
}

@keyframes ovSpin { to { transform: rotate(360deg) } }
@keyframes ovDraw { from { stroke-dasharray: 0 600 } }

/* ---------- Card edges (last, as in Overview.css) ---------- */
.ov .ov-card, .ov .ov-stages, .ov .ov-store, .ov .ov-clear { border-left: 2px solid var(--ov-muted); }

/* ---------- Responsive ---------- */
@media (max-width: 1180px) { .ov .ov-grid { grid-template-columns: minmax(0, 1fr) 312px; } }
@media (max-width: 1240px) and (min-width: 1001px) {
  .ov .ov-task { grid-template-columns: 2.6rem minmax(0, 1fr); }
  .ov .ov-task-end { grid-column: 2; align-self: auto; justify-content: space-between; width: 100%; margin-top: 0.85rem; padding-top: 0.85rem; border-top: 1px dashed var(--ov-line-soft); }
  .ov .ov-amt { text-align: left; }
}
@media (max-width: 1000px) {
  .ov .ov-grid { grid-template-columns: minmax(0, 1fr); }
  .ov .ov-rail { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); align-items: start; }
  .ov .ov-rail > .is-wide { grid-column: 1 / -1; }
}
@media (max-width: 720px) {
  .ov .ov-wrap { padding-inline: 1.15rem; }
  .ov .ov-top { padding: 1.6rem 0 1.5rem; }
  .ov .ov-title { font-size: clamp(1.5rem, 7vw, 1.9rem); line-height: 1.14; max-width: none; }
  .ov .ov-eyebrow { margin-bottom: 0.4rem; }
  .ov .ov-lede { font-size: var(--ov-sm); }
  .ov .ov-search { grid-template-columns: minmax(0, 1fr); }
  .ov .ov-sepv { display: none; }
  .ov .ov-body { padding: 1.5rem 0 2.5rem; }
  .ov .ov-card-pad, .ov .ov-money, .ov .ov-store, .ov .ov-stages { padding: 1.25rem; }
  .ov .ov-rail { grid-template-columns: minmax(0, 1fr); }
  .ov .ov-task { grid-template-columns: 1.9rem minmax(0, 1fr); gap: 0 0.6rem; }
  .ov .ov-task.is-plain { grid-template-columns: 1.9rem minmax(0, 1fr); }
  .ov .ov-task-meta { flex-wrap: wrap; row-gap: 0.15rem; }
  .ov .ov-task-row { display: block; }
  .ov .ov-task-do { display: inline; margin-right: 0.45rem; }
  .ov .ov-pill { display: inline-block; vertical-align: 0.12em; }
  .ov .ov-task-n { font-size: var(--ov-lg); }
  .ov .ov-task-end { grid-column: 1 / -1; align-self: auto; justify-content: space-between; width: 100%; min-width: 0; margin-top: 0.9rem; padding-top: 0.9rem; border-top: 1px dashed var(--ov-line-soft); }
  .ov .ov-amt { text-align: left; }
  .ov .ov-stages .ov-head { display: block; }
  .ov .ov-stages .ov-head-note { display: block; margin-top: 0.2rem; }
  .ov .tp-list { grid-template-columns: minmax(0, 1fr); gap: 0.75rem; }
  .ov .tp-item.is-row { flex-direction: row; }
  .ov .tp-item.is-row .tp-img { width: 112px; flex: none; aspect-ratio: auto; border-bottom: 0; border-right: 1px solid var(--ov-line-soft); }
  .ov .tp-fig { min-height: 0; }
  .ov .tp-fig-v { font-size: var(--ov-xl); }
  .ov .tp-main { padding: 0.7rem 0.75rem; }
  .ov .ms-foot { flex-direction: column; align-items: stretch; gap: 0.5rem; }
  .ov .ms-foot .ms-btn { width: 100%; }
  .ov .ms-step { align-items: flex-start; }
  .ov .ms-mark { margin-top: 0.1rem; }
  .ov .ov-link { display: inline-block; padding-block: 0.75rem; margin-block: -0.75rem; }
}
@media (prefers-reduced-motion: reduce) {
  .ov *, .ov *::before, .ov *::after { transition: none !important; animation: none !important; }
}
`
