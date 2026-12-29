// Dates are shown as "4 Jan 2027"; a range inside one month as "2 – 17 Jan 2027".
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

function parts(value) {
  const [y, m, d] = String(value).slice(0, 10).split("-").map(Number);
  return { y, m: MONTHS[m - 1], d };
}

export function formatDate(value) {
  const p = parts(value);
  return `${p.d} ${p.m} ${p.y}`;
}

export function formatRange(start, end) {
  if (!end || start === end) return formatDate(start);
  const a = parts(start), b = parts(end);
  if (a.y === b.y && a.m === b.m) return `${a.d} – ${b.d} ${b.m} ${b.y}`;
  if (a.y === b.y) return `${a.d} ${a.m} – ${b.d} ${b.m} ${b.y}`;
  return `${formatDate(start)} – ${formatDate(end)}`;
}
