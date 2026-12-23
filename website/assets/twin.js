// Matched, weakly coupled resonators with saturating gain. See simulations/twin.
(() => {
  const panel = document.querySelector('#twin-model');
  const sweep = JSON.parse(panel.dataset.sweep);
  const distance = panel.querySelector('#distance');
  const load = panel.querySelector('#load');
  const plot = panel.querySelector('svg');
  const f0 = 6.78; // MHz
  const first = sweep[0][0];
  const last = sweep[sweep.length - 1][0];
  const step = sweep[1][0] - first;
  const fmt = n => n.toFixed(3);
  const lower = '#006c63', upper = '#a6440b', single = '#4f5672';

  function render() {
    const q = Number(load.value);
    const mm = Number(distance.value);
    const k = sweep[(mm - first) / step][1];
    // Interpolate the coupling, then solve for the separation of each branch
    // from the centre. The weak-coupling solution has reduced net gain.
    const offset = coupling => f0 / 2 * Math.sqrt(Math.max(0, coupling ** 2 - 1 / q ** 2));
    const split = offset(k);
    const frequencies = split > 0 ? fmt(f0 - split) + ' and ' + fmt(f0 + split) : fmt(f0);
    const points = [];
    let boundary = null;
    for (let i = 1; i < sweep.length; i++) {
      const [d, a] = sweep[i - 1], b = sweep[i][1];
      if (a >= 1 / q && b < 1 / q) boundary = d + step * (a - 1 / q) / (a - b);
      for (let j = 0; j < 10; j++) {
        const coupling = a + (b - a) * j / 10;
        if (coupling > 1 / q) points.push([d + step * j / 10, offset(coupling)]);
      }
    }
    if (boundary !== null) points.push([boundary, 0]);
    if (sweep[sweep.length - 1][1] > 1/q) points.push([last, offset(sweep[sweep.length - 1][1])]);

    const status = split > 0 ? 'Two possible frequencies' : 'One central frequency';
    const note = boundary !== null
      ? 'The two solutions meet near ' + Math.round(boundary) + ' mm. Beyond that spacing only the central solution remains.'
      : points.length ? 'The split persists over the entire range.' :
        'At this load, receiver losses are too high for a split even at the closest spacing.';
    panel.querySelector('#distance-value').textContent = mm + ' mm';
    distance.setAttribute('aria-valuetext', mm + ' millimetres');
    panel.querySelector('#prediction').textContent = frequencies + ' MHz';
    panel.querySelector('#conditions').textContent = status + ' · Q = ' + q.toFixed(1) + ' · |k|Q = ' + (k*q).toFixed(2);
    panel.querySelector('#sweep-caption').textContent = note;

    const width = Math.max(246, Math.round(plot.getBoundingClientRect().width));
    const small = width < 440;
    const h = small ? 207 : 252;
    const left = 47, right = width - 15, top = 29, bottom = h - 30;
    const x = d => left + (d - first) / (last - first) * (right - left);
    const y = f => top + (6.93 - f) / 0.30 * (bottom - top);
    const line = (a,b,c,d,color,style='') =>
      `<line x1="${a}" y1="${b}" x2="${c}" y2="${d}" stroke="${color}" ${style}/>`;
    const text = (a,b,label,align='middle') =>
      `<text x="${a}" y="${b}" text-anchor="${align}">${label}</text>`;
    const dot = (f,color) =>
      `<circle cx="${x(mm)}" cy="${y(f)}" r="5" fill="${color}" stroke="#fff" stroke-width="2"/>`;
    plot.setAttribute('viewBox', '0 0 ' + width + ' ' + h);
    let svg = '<title id="sweep-title">Predicted frequencies by coil spacing</title>' +
      `<desc id="sweep-desc">${note} At ${mm} mm the model gives ${frequencies} MHz.</desc>`;
    svg += text(1, 12, 'MHz', 'start') + text(width - 1, 12, 'Coil centres (mm)', 'end');
    for (const f of [6.63, 6.705, 6.78, 6.855, 6.93]) {
      svg += text(left - 6, y(f) + 4, fmt(f), 'end');
      svg += line(left, y(f), right, y(f), '#cbdcd6');
    }
    for (const d of (small ? [150, 200, 250, 300, 360] : [150, 180, 210, 240, 270, 300, 330, 360])) {
      svg += text(x(d), h - 9, d);
    }
    if (boundary !== null || !points.length) {
      svg += line(x(boundary ?? first), y(f0), right, y(f0), single, 'stroke-width="2.7"');
    }
    for (const [sign, color] of [[-1, lower], [1, upper]]) {
      const path = points.map(([d, df]) => x(d).toFixed(2) + ',' + y(f0 + sign*df).toFixed(2)).join(' ');
      if (path) svg += `<polyline fill="none" stroke="${color}" stroke-width="2.7" points="${path}"/>`;
    }
    svg += line(x(mm), top, x(mm), bottom, '#34575a', 'stroke-dasharray="4 3"');
    svg += split ? dot(f0 - split, lower) + dot(f0 + split, upper) : dot(f0, single);
    plot.innerHTML = svg;
  }

  distance.addEventListener('input', render);
  load.addEventListener('change', render);
  panel.hidden = false;
  render();
  new ResizeObserver(render).observe(panel);
})();
