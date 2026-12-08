(() => {
  const b = [...document.querySelectorAll('button')].find((x) => x.textContent.trim() === 'Salida');
  const key = Object.keys(b).find((k) => k.startsWith('__reactFiber'));
  let cur = b[key];
  let patioFiber = null;
  while (cur) {
    const t = cur.type;
    const name = typeof t === 'function' ? (t.displayName || t.name) : '';
    if (name === 'Patio') { patioFiber = cur; break; }
    cur = cur.return;
  }
  if (!patioFiber) { return { ok: false, reason: 'no patio fiber' }; }
  const memo = patioFiber.memoizedState;
  const hooks = [];
  let h = memo;
  for (let i = 0; i < 12 && h; i++) {
    hooks.push({ i: i, state: h.memoizedState, queueLen: h.queue ? (h.queue.pending ? h.queue.pending.length : 0) : 0 });
    h = h.next;
  }
  const hookValues = [];
  for (const hook of hooks) {
    const st = hook.state;
    const v = st && st.memoizedState !== undefined ? st.memoizedState : undefined;
    hookValues.push({ i: hook.i, v });
  }
  return { ok: true, hooks, hookValues };
})()
