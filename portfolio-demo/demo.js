'use strict';

const branches = {
  lima: [[25281, 217], [27912, 232], [32650, 267], [31428, 251], [36218, 283], [38479, 298]],
  arequipa: [[15820, 144], [16930, 151], [18872, 160], [19341, 169], [22321, 181], [21860, 173]],
  trujillo: [[11180, 105], [12472, 109], [12753, 112], [13850, 119], [14927, 128], [16629, 132]],
};
const months = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio'];
const ranges = { all: [0, 6], q1: [0, 3], q2: [3, 6] };
const currency = new Intl.NumberFormat('es-PE', { style: 'currency', currency: 'PEN' });
const integer = new Intl.NumberFormat('es-PE');
const element = (id) => document.getElementById(id);
const branch = element('branch');
const period = element('period');
const download = element('download');
let rows = [];

function render(announce = false) {
  const selected = branch.value === 'all' ? Object.values(branches) : [branches[branch.value]];
  const [start, end] = ranges[period.value];
  rows = months.map((month, i) => ({
    month,
    revenue: selected.reduce((sum, values) => sum + values[i][0], 0),
    sales: selected.reduce((sum, values) => sum + values[i][1], 0),
  })).slice(start, end);

  const revenue = rows.reduce((sum, row) => sum + row.revenue, 0);
  const sales = rows.reduce((sum, row) => sum + row.sales, 0);
  element('revenue').textContent = currency.format(revenue);
  element('sales').textContent = integer.format(sales);
  element('ticket').textContent = currency.format(revenue / sales);

  const chart = element('chart');
  chart.classList.toggle('short', rows.length === 3);
  const maxRevenue = Math.max(...rows.map((row) => row.revenue));
  chart.replaceChildren(...rows.map((row) => {
    const bar = document.createElement('div');
    const track = document.createElement('div');
    const fill = document.createElement('span');
    bar.className = 'bar';
    track.className = 'track';
    fill.className = 'fill';
    // Set a numeric CSS property without adding an inline stylesheet.
    fill.style.height = `${100 * row.revenue / maxRevenue}%`;
    track.append(fill);
    bar.append(track, row.month.slice(0, 3));
    return bar;
  }));
  element('monthly').replaceChildren(...rows.map((row) => {
    const tr = document.createElement('tr');
    const month = document.createElement('th');
    month.scope = 'row';
    month.textContent = row.month;
    tr.append(month, ...[currency.format(row.revenue), integer.format(row.sales)].map((value) => {
      const td = document.createElement('td');
      td.textContent = value;
      return td;
    }));
    return tr;
  }));
  if (announce) {
    element('status').textContent = `${branch.selectedOptions[0].text}, ${period.selectedOptions[0].text}: ${integer.format(sales)} ventas e ingresos de ${currency.format(revenue)}.`;
  }
}

function downloadCsv() {
  const csv = ['Mes,Ingresos PEN,Ventas', ...rows.map(({ month, revenue, sales }) => `${month},${revenue},${sales}`)].join('\r\n');
  const url = URL.createObjectURL(new Blob(['\uFEFF', csv], { type: 'text/csv;charset=utf-8' }));
  const link = document.createElement('a');
  link.href = url;
  link.download = 'datapulse-ventas-demo.csv';
  link.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

branch.addEventListener('change', () => render(true));
period.addEventListener('change', () => render(true));
branch.form.addEventListener('reset', () => window.setTimeout(() => render(true), 0));
download.addEventListener('click', downloadCsv);
render();
download.disabled = false;
