// Little Letters glyph library.
// Coordinates: y = 0 top line, 0.5 middle line, 1 baseline, up to 1.35 for descenders.
// x is in the same units (1 unit = one line-height). Each stroke is an ordered point list
// in the direction a child should draw it. Works in the browser (window.LL_GLYPHS) and in Node.
(function (root) {
  const D = Math.PI / 180;
  const L = (x1, y1, x2, y2) => {
    const n = Math.max(2, Math.ceil(Math.hypot(x2 - x1, y2 - y1) / 0.04));
    const p = [];
    for (let i = 0; i <= n; i++) p.push([x1 + (x2 - x1) * i / n, y1 + (y2 - y1) * i / n]);
    return p;
  };
  // Arc from angle a0 to a1 (degrees, screen coords: 0 = right, 90 = down, -90 = up).
  const A = (cx, cy, rx, ry, a0, a1) => {
    const n = Math.max(6, Math.ceil(Math.abs(a1 - a0) / 8));
    const p = [];
    for (let i = 0; i <= n; i++) {
      const t = (a0 + (a1 - a0) * i / n) * D;
      p.push([cx + rx * Math.cos(t), cy + ry * Math.sin(t)]);
    }
    return p;
  };
  const Q = (p0, c, p1) => {
    const p = [];
    for (let i = 0; i <= 16; i++) {
      const t = i / 16, u = 1 - t;
      p.push([u * u * p0[0] + 2 * u * t * c[0] + t * t * p1[0], u * u * p0[1] + 2 * u * t * c[1] + t * t * p1[1]]);
    }
    return p;
  };
  const cat = (...parts) => {
    const out = [];
    parts.forEach(pt => pt.forEach((q, i) => { if (!(i === 0 && out.length)) out.push(q); }));
    return out;
  };
  const dot = (x, y) => [[x, y], [x, y + 0.001]];

  // Reusable bits
  const magicC = () => A(0.27, 0.75, 0.27, 0.25, -40, -320);
  const smallO = () => A(0.27, 0.75, 0.27, 0.25, -90, -450);

  const G = [];
  const add = (ch, world, strokes, word, sticker, say) => G.push({ ch, world, strokes, word, sticker, say });

  // World 0: warm-up shapes
  add('line', 0, [L(0, 0, 0, 1)], 'line', '🖍️', 'Draw a line down, from the top to the bottom!');
  add('flat', 0, [L(0, 0.5, 0.9, 0.5)], 'line', '🌊', 'Draw a line across, like the sea!');
  add('circle', 0, [A(0.5, 0.5, 0.5, 0.5, -90, -450)], 'circle', '🍪', 'Draw a big round circle, like a cookie!');
  add('cross', 0, [L(0.45, 0, 0.45, 1), L(0, 0.5, 0.9, 0.5)], 'cross', '🌟', 'Draw a cross. Down, then across!');
  add('square', 0, [cat(L(0, 0, 0, 1), L(0, 1, 1, 1), L(1, 1, 1, 0), L(1, 0, 0, 0))], 'square', '🎁', 'Draw a square, like a present!');

  // World 1: straight capitals
  add('L', 1, [cat(L(0, 0, 0, 1), L(0, 1, 0.6, 1))], 'lion', '🦁');
  add('F', 1, [L(0, 0, 0, 1), L(0, 0, 0.6, 0), L(0, 0.5, 0.5, 0.5)], 'frog', '🐸');
  add('E', 1, [L(0, 0, 0, 1), L(0, 0, 0.6, 0), L(0, 0.5, 0.5, 0.5), L(0, 1, 0.6, 1)], 'elephant', '🐘');
  add('H', 1, [L(0, 0, 0, 1), L(0.6, 0, 0.6, 1), L(0, 0.5, 0.6, 0.5)], 'hat', '🎩');
  add('T', 1, [L(0, 0, 0.7, 0), L(0.35, 0, 0.35, 1)], 'tiger', '🐯');
  add('I', 1, [L(0.3, 0, 0.3, 1), L(0, 0, 0.6, 0), L(0, 1, 0.6, 1)], 'ice cream', '🍦');

  // World 2: curvy capitals
  add('C', 2, [A(0.5, 0.5, 0.45, 0.5, -40, -320)], 'cat', '🐱');
  add('O', 2, [A(0.5, 0.5, 0.5, 0.5, -90, -450)], 'octopus', '🐙');
  add('Q', 2, [A(0.5, 0.5, 0.5, 0.5, -90, -450), L(0.6, 0.72, 1, 1)], 'queen', '👑');
  add('G', 2, [cat(A(0.5, 0.5, 0.45, 0.5, -40, -330), L(0.89, 0.75, 0.92, 0.55), L(0.92, 0.55, 0.6, 0.55))], 'giraffe', '🦒');
  add('U', 2, [cat(L(0, 0, 0, 0.65), A(0.35, 0.65, 0.35, 0.35, 180, 0), L(0.7, 0.65, 0.7, 0))], 'umbrella', '☂️');
  add('D', 2, [L(0, 0, 0, 1), cat(L(0, 0, 0.2, 0), A(0.2, 0.5, 0.5, 0.5, -90, 90), L(0.2, 1, 0, 1))], 'dog', '🐶');
  add('P', 2, [L(0, 0, 0, 1), cat(L(0, 0, 0.3, 0), A(0.3, 0.27, 0.27, 0.27, -90, 90), L(0.3, 0.54, 0, 0.54))], 'penguin', '🐧');
  add('B', 2, [L(0, 0, 0, 1), cat(L(0, 0, 0.3, 0), A(0.3, 0.25, 0.25, 0.25, -90, 90), L(0.3, 0.5, 0, 0.5)), cat(L(0, 0.5, 0.35, 0.5), A(0.35, 0.75, 0.25, 0.25, -90, 90), L(0.35, 1, 0, 1))], 'butterfly', '🦋');
  add('R', 2, [L(0, 0, 0, 1), cat(L(0, 0, 0.3, 0), A(0.3, 0.27, 0.27, 0.27, -90, 90), L(0.3, 0.54, 0, 0.54)), L(0.25, 0.54, 0.65, 1)], 'rainbow', '🌈');
  add('J', 2, [cat(L(0.5, 0, 0.5, 0.75), A(0.25, 0.75, 0.25, 0.25, 0, 180)), L(0.2, 0, 0.8, 0)], 'juice', '🧃');
  add('S', 2, [cat(A(0.3, 0.25, 0.3, 0.25, -20, -270), A(0.3, 0.75, 0.3, 0.25, -90, 160))], 'snake', '🐍');

  // World 3: pointy capitals
  add('V', 3, [cat(L(0, 0, 0.35, 1), L(0.35, 1, 0.7, 0))], 'violin', '🎻');
  add('A', 3, [L(0.35, 0, 0, 1), L(0.35, 0, 0.7, 1), L(0.13, 0.62, 0.57, 0.62)], 'apple', '🍎');
  add('W', 3, [cat(L(0, 0, 0.22, 1), L(0.22, 1, 0.45, 0.3), L(0.45, 0.3, 0.68, 1), L(0.68, 1, 0.9, 0))], 'whale', '🐳');
  add('M', 3, [L(0, 0, 0, 1), cat(L(0, 0, 0.4, 0.65), L(0.4, 0.65, 0.8, 0), L(0.8, 0, 0.8, 1))], 'monkey', '🐒');
  add('N', 3, [L(0, 0, 0, 1), cat(L(0, 0, 0.65, 1), L(0.65, 1, 0.65, 0))], 'nuts', '🥜');
  add('K', 3, [L(0, 0, 0, 1), L(0.6, 0, 0, 0.55), L(0.15, 0.45, 0.65, 1)], 'key', '🔑');
  add('X', 3, [L(0, 0, 0.7, 1), L(0.7, 0, 0, 1)], 'fox', '🦊', 'X! X says ks, like at the end of fox!');
  add('Y', 3, [L(0, 0, 0.35, 0.5), L(0.7, 0, 0, 1)], 'yarn', '🧶');
  add('Z', 3, [cat(L(0, 0, 0.7, 0), L(0.7, 0, 0, 1), L(0, 1, 0.7, 1))], 'zebra', '🦓');

  // World 4: numbers
  add('1', 4, [cat(L(0.05, 0.2, 0.3, 0), L(0.3, 0, 0.3, 1))], 'one', '🚀', 'One!');
  add('0', 4, [A(0.35, 0.5, 0.35, 0.5, -90, -450)], 'zero', '🍩', 'Zero! Round like a donut!');
  add('7', 4, [cat(L(0, 0, 0.65, 0), L(0.65, 0, 0.2, 1))], 'seven', '🍭', 'Seven!');
  add('4', 4, [cat(L(0.45, 0, 0, 0.65), L(0, 0.65, 0.7, 0.65)), L(0.5, 0, 0.5, 1)], 'four', '⛵', 'Four! It looks like a little boat sail!');
  add('2', 4, [cat(A(0.32, 0.3, 0.3, 0.3, -160, 20), L(0.6, 0.4, 0, 1), L(0, 1, 0.65, 1))], 'two', '🦢', 'Two! Like a swan!');
  add('3', 4, [cat(A(0.3, 0.25, 0.3, 0.25, -150, 90), A(0.3, 0.75, 0.3, 0.25, -90, 150))], 'three', '🐝', 'Three!');
  add('5', 4, [cat(L(0.08, 0, 0.09, 0.45), A(0.32, 0.68, 0.32, 0.32, -135, 135)), L(0.08, 0, 0.6, 0)], 'five', '🐞', 'Five!');
  add('6', 4, [cat(Q([0.55, 0], [0.02, 0.15], [0.03, 0.68]), A(0.33, 0.68, 0.3, 0.32, 180, -180))], 'six', '🐌', 'Six!');
  add('9', 4, [cat(A(0.3, 0.3, 0.28, 0.3, 0, -360), L(0.58, 0.3, 0.58, 1))], 'nine', '🎈', 'Nine! Like a balloon on a string!');
  add('8', 4, [cat(A(0.3, 0.25, 0.25, 0.25, -20, -270), A(0.3, 0.75, 0.3, 0.25, -90, 270), A(0.3, 0.25, 0.25, 0.25, 90, -20))], 'eight', '⛄', 'Eight! Like a snowman!');

  // World 5: magic-c lowercase
  add('c', 5, [magicC()], 'carrot', '🥕');
  add('o', 5, [smallO()], 'owl', '🦉');
  add('a', 5, [magicC(), L(0.54, 0.5, 0.54, 1)], 'ant', '🐜');
  add('d', 5, [magicC(), L(0.54, 0, 0.54, 1)], 'duck', '🦆');
  add('g', 5, [magicC(), cat(L(0.54, 0.5, 0.54, 1.15), A(0.3, 1.15, 0.24, 0.2, 0, 160))], 'grapes', '🍇');
  add('q', 5, [magicC(), L(0.54, 0.5, 0.54, 1.35)], 'queen', '👸');
  add('e', 5, [cat(L(0, 0.75, 0.54, 0.75), A(0.27, 0.75, 0.27, 0.25, 0, -320))], 'egg', '🥚');
  add('s', 5, [cat(A(0.2, 0.625, 0.2, 0.125, -20, -270), A(0.2, 0.875, 0.2, 0.125, -90, 160))], 'sun', '☀️');

  // World 6: tall and tunnel lowercase
  add('l', 6, [L(0, 0, 0, 1)], 'lemon', '🍋');
  add('t', 6, [L(0.2, 0.1, 0.2, 1), L(0, 0.5, 0.42, 0.5)], 'turtle', '🐢');
  add('i', 6, [L(0.1, 0.5, 0.1, 1), dot(0.1, 0.3)], 'insect', '🐛');
  add('j', 6, [cat(L(0.35, 0.5, 0.35, 1.15), A(0.15, 1.15, 0.2, 0.2, 0, 160)), dot(0.35, 0.3)], 'jam', '🍯');
  add('k', 6, [L(0, 0, 0, 1), L(0.45, 0.5, 0, 0.8), L(0.12, 0.73, 0.48, 1)], 'koala', '🐨');
  add('h', 6, [L(0, 0, 0, 1), cat(A(0.27, 0.72, 0.27, 0.22, 180, 360), L(0.54, 0.72, 0.54, 1))], 'horse', '🐴');
  add('b', 6, [L(0, 0, 0, 1), A(0.27, 0.75, 0.27, 0.25, -160, 180)], 'ball', '⚽');
  add('n', 6, [L(0, 0.5, 0, 1), cat(A(0.25, 0.72, 0.25, 0.22, 180, 360), L(0.5, 0.72, 0.5, 1))], 'nose', '👃');
  add('m', 6, [L(0, 0.5, 0, 1), cat(A(0.2, 0.7, 0.2, 0.2, 180, 360), L(0.4, 0.7, 0.4, 1)), cat(A(0.6, 0.7, 0.2, 0.2, 180, 360), L(0.8, 0.7, 0.8, 1))], 'moon', '🌙');
  add('r', 6, [L(0, 0.5, 0, 1), A(0.25, 0.72, 0.25, 0.2, 180, 310)], 'rabbit', '🐇');
  add('p', 6, [L(0, 0.5, 0, 1.35), A(0.27, 0.75, 0.27, 0.25, -160, 180)], 'pizza', '🍕');
  add('u', 6, [cat(L(0, 0.5, 0, 0.8), A(0.25, 0.8, 0.25, 0.2, 180, 0), L(0.5, 0.8, 0.5, 0.5)), L(0.5, 0.5, 0.5, 1)], 'unicorn', '🦄');
  add('f', 6, [cat(A(0.42, 0.15, 0.2, 0.15, -20, -180), L(0.22, 0.15, 0.22, 1)), L(0, 0.5, 0.45, 0.5)], 'fish', '🐟');
  add('y', 6, [L(0, 0.5, 0.27, 0.95), L(0.54, 0.5, 0.1, 1.35)], 'yellow', '💛');

  // World 7: pointy lowercase
  add('v', 7, [cat(L(0, 0.5, 0.25, 1), L(0.25, 1, 0.5, 0.5))], 'volcano', '🌋');
  add('w', 7, [cat(L(0, 0.5, 0.17, 1), L(0.17, 1, 0.34, 0.6), L(0.34, 0.6, 0.51, 1), L(0.51, 1, 0.68, 0.5))], 'watermelon', '🍉');
  add('x', 7, [L(0, 0.5, 0.5, 1), L(0.5, 0.5, 0, 1)], 'box', '📦', 'Small x! x says ks, like at the end of box!');
  add('z', 7, [cat(L(0, 0.5, 0.5, 0.5), L(0.5, 0.5, 0, 1), L(0, 1, 0.5, 1))], 'zap', '⚡');

  // World 8: Shape Park. Closed shapes can be drawn from any corner, in one go or side by side.
  const star = () => { const pts = []; for (let k = 0; k <= 5; k++) { const a = (-90 + 144 * k) * D; pts.push([0.5 + 0.5 * Math.cos(a), 0.53 + 0.5 * Math.sin(a)]); } return cat(...pts.slice(1).map((p, k) => L(pts[k][0], pts[k][1], p[0], p[1]))); };
  add('triangle', 8, [cat(L(0.5, 0, 0, 1), L(0, 1, 1, 1), L(1, 1, 0.5, 0))], 'triangle', '⛺', 'Draw a triangle, like a tent! Three sides!');
  add('rectangle', 8, [cat(L(0, 0.15, 0, 0.85), L(0, 0.85, 1.5, 0.85), L(1.5, 0.85, 1.5, 0.15), L(1.5, 0.15, 0, 0.15))], 'rectangle', '🚪', 'Draw a rectangle, like a door! Two long sides and two short sides!');
  add('diamond', 8, [cat(L(0.45, 0, 0, 0.5), L(0, 0.5, 0.45, 1), L(0.45, 1, 0.9, 0.5), L(0.9, 0.5, 0.45, 0))], 'diamond', '💎', 'Draw a diamond, all sparkly!');
  add('oval', 8, [A(0.6, 0.5, 0.6, 0.38, -90, -450)], 'oval', '🥔', 'Draw an oval, like a potato!');
  add('heart', 8, [cat(L(0.5, 1, 0.08, 0.415), A(0.28, 0.3, 0.23, 0.23, 150, 340), A(0.72, 0.3, 0.23, 0.23, 200, 390), L(0.92, 0.415, 0.5, 1))], 'heart', '❤️', 'Draw a heart! Full of love!');
  add('star', 8, [star()], 'star', '⭐', 'Draw a star! Up, down, across, across, down!');
  add('zigzag', 8, [cat(L(0, 0.8, 0.3, 0.2), L(0.3, 0.2, 0.6, 0.8), L(0.6, 0.8, 0.9, 0.2), L(0.9, 0.2, 1.2, 0.8), L(1.2, 0.8, 1.5, 0.2))], 'zigzag', '🎢', 'Draw a zigzag, up and down like a roller coaster!');
  add('wave', 8, [(() => { const p = []; for (let i = 0; i <= 48; i++) { const x = i / 48 * 1.6; p.push([x, 0.5 - 0.28 * Math.sin(x / 1.6 * 4 * Math.PI)]); } return p; })()], 'wave', '🐬', 'Draw a wavy line, like the sea!');

  const PHON = { A: 'a', B: 'buh', C: 'kuh', D: 'duh', E: 'eh', F: 'fff', G: 'guh', H: 'huh', I: 'ih', J: 'juh', K: 'kuh', L: 'lll', M: 'mmm', N: 'nnn', O: 'aw', P: 'puh', Q: 'kwuh', R: 'rrr', S: 'sss', T: 'tuh', U: 'uh', V: 'vvv', W: 'wuh', X: 'ks', Y: 'yuh', Z: 'zzz' };
  const WORLDS = [
    { name: 'Warm-up Wiggles', hue: 145 },
    { name: 'Straight Street', hue: 205 },
    { name: 'Curly Cove', hue: 25 },
    { name: 'Pointy Peaks', hue: 265 },
    { name: 'Number Island', hue: 330 },
    { name: 'Magic-c Meadow', hue: 95 },
    { name: 'Tall Tree Town', hue: 175 },
    { name: 'Zigzag Bay', hue: 45 },
    { name: 'Shape Park', hue: 350 },
  ];

  G.forEach((g, i) => {
    g.id = g.ch;
    g.order = i;
    g.isShape = !/^[0-9A-Za-z]$/.test(g.ch);
    g.isDigit = /^[0-9]$/.test(g.ch);
    g.isUpper = /^[A-Z]$/.test(g.ch);
    g.isLower = /^[a-z]$/.test(g.ch);
    if (!g.say) {
      if (g.isUpper) g.say = `Big ${g.ch}! ${g.ch} says ${PHON[g.ch]}, like ${g.word}!`;
      else if (g.isLower) g.say = `Small ${g.ch}! ${g.ch} says ${PHON[g.ch.toUpperCase()]}, like ${g.word}!`;
    }
    g.ask = g.isShape ? `Can you draw ${/^[aeiou]/.test(g.word) ? 'an' : 'a'} ${g.word}?` : g.isDigit ? `Can you write the number ${g.word}?` : g.isUpper ? `Can you write big ${g.ch}?` : `Can you write small ${g.ch}?`;
    let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
    g.strokes.forEach(s => s.forEach(([x, y]) => { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }));
    g.bounds = { x0, x1, y0, y1, w: x1 - x0 };
  });

  // Classes for the recognizer (shapes excluded): 0-9, A-Z, a-z = 62.
  const CLASSES = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'.split('');
  // Characters that look the same when written by hand; any member counts as the target.
  const EQUIV = [['o', 'O', '0'], ['l', 'I', '1'], ['c', 'C'], ['s', 'S'], ['v', 'V'], ['w', 'W'], ['x', 'X'], ['z', 'Z'], ['p', 'P'], ['k', 'K'], ['u', 'U'], ['y', 'Y'], ['j', 'J'], ['q', '9'], ['g', '9'], ['S', '5'], ['Z', '2'], ['B', '8'], ['D', '0'], ['b', '6']];

  const api = { GLYPHS: G, WORLDS, CLASSES, EQUIV };
  if (typeof module !== 'undefined') module.exports = api; else root.LL_GLYPHS = api;
})(typeof window !== 'undefined' ? window : globalThis);
