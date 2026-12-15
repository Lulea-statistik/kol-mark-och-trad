/* Samlad huvudsida. Endast redan verifierade #275-beräkningar laddas.
 * De två ankarprodukterna är separata och inte harmoniserad biologisk tillväxt.
 */
(() => {
  'use strict';
  const select = document.getElementById('scenario-choice');
  const status = document.getElementById('scenario-status');
  const canvas = document.getElementById('landing-backcast-chart');
  const tbody = document.getElementById('scenario-table-rows');
  const highlights = document.getElementById('scenario-highlights');
  if (!select || !status || !canvas || !tbody || !highlights) return;

  const nfmt = (value, digits = 1) =>
    Number.isFinite(value)
      ? Number(value).toLocaleString('sv-SE', { minimumFractionDigits: digits, maximumFractionDigits: digits })
      : '–';

  const EXPECTED = 'REAL_FULL_CITY_LOCKED_DUAL_ANCHOR_2015_2018_HARVEST_FREE_SENSITIVITY_275_NOT_PHYSICAL_GROWTH';
  const scenarioNames = { low: 'Låg', central: 'Central', high: 'Hög' };
  const labels = Array.from({ length: 16 }, (_, i) => 2003 + i);
  let rows = null;
  let chart = null;

  function validate(source) {
    if (source.status !== EXPECTED ||
        source.analysis_crs !== 'EPSG:3006' ||
        source.cell_size_m !== 25 ||
        source.locked_2003_2018_no_registered_harvest_cells !== 1286044 ||
        source.locked_area_ha !== 80377.75 ||
        source['2015_and_2018_biomass_product_components_harmonized'] !== false ||
        source.same_cell_raw_product_difference_is_observed_biological_growth !== false ||
        source.physical_historical_biomass_tonnes_calibrated !== false ||
        !Array.isArray(source.annual) || source.annual.length !== 29) {
      throw new Error('Källfilens status, jämförelsepopulation eller definition har ändrats.');
    }
    const byAnchor = {};
    for (const anchor of [2015, 2018]) {
      const current = source.annual.filter((row) => row.anchor === anchor);
      if (current.length !== anchor - 2003 + 1 ||
          current.some((row) => row.locked_cells !== 1286044 ||
            !row.scenarios || !['low', 'central', 'high'].every((name) =>
              row.scenarios[name] &&
              Number.isFinite(row.scenarios[name].lower_index_anchor100) &&
              Number.isFinite(row.scenarios[name].upper_index_anchor100)))) {
        throw new Error('En eller flera källbaserade årsberäkningar saknas.');
      }
      byAnchor[anchor] = new Map(current.map((row) => [row.year, row]));
      if (byAnchor[anchor].size !== current.length ||
          !labels.slice(0, anchor - 2003 + 1).every((year) => byAnchor[anchor].has(year))) {
        throw new Error('Årserierna saknar ett eller flera år.');
      }
      for (const scenario of ['low', 'central', 'high']) {
        const endpoint = byAnchor[anchor].get(anchor).scenarios[scenario];
        if (endpoint.lower_index_anchor100 !== 100 || endpoint.upper_index_anchor100 !== 100) {
          throw new Error('Index 100 vid eget ankare har ändrats.');
        }
      }
    }
    return byAnchor;
  }

  function range(anchor, year, choice) {
    if (year > anchor) return null;
    const row = rows[anchor].get(year);
    const value = row?.scenarios?.[choice];
    if (!value) return null;
    const low = Math.min(value.lower_index_anchor100, value.upper_index_anchor100);
    const high = Math.max(value.lower_index_anchor100, value.upper_index_anchor100);
    return { low, high, mid: (low + high) / 2 };
  }

  function makeSeries(anchor, choice) {
    const color = anchor === 2015 ? '#276e5b' : '#b17536';
    const name = anchor === 2015 ? 'SLU2015 – bakåt från 2015' : 'SGD2 – bakåt från 2018';
    return {
      label: name,
      data: labels.map((year) => range(anchor, year, choice)?.mid ?? null),
      borderColor: color,
      backgroundColor: color,
      borderWidth: 3,
      tension: 0,
      spanGaps: false,
      pointRadius: labels.map((year) => year === anchor ? 6 : year === 2003 ? 4 : 1.5),
      pointHoverRadius: 6,
      pointStyle: labels.map((year) => year === anchor ? 'rectRot' : 'circle')
    };
  }

  function showRanges(choice) {
    highlights.replaceChildren();
    for (const anchor of [2015, 2018]) {
      const v = range(anchor, 2003, choice);
      const box = document.createElement('div');
      box.className = 'landing-scenario-highlight';
      const tag = document.createElement('span');
      tag.textContent = anchor === 2015 ? 'Från SLU2015 till 2003' : 'Från SGD2/2018 till 2003';
      const figure = document.createElement('strong');
      figure.textContent = nfmt(v.low) + '–' + nfmt(v.high) + ' %';
      const note = document.createElement('small');
      note.textContent = 'av respektive modellankares nivå vid antagna tillväxttal. Inte observerad biomassa 2003.';
      box.append(tag, figure, note);
      highlights.appendChild(box);
    }
  }

  function showTable(choice) {
    tbody.replaceChildren();
    for (const year of [2003, 2005, 2010, 2015, 2018]) {
      const tr = document.createElement('tr');
      const yearCell = document.createElement('th');
      yearCell.scope = 'row';
      yearCell.textContent = String(year);
      tr.appendChild(yearCell);
      for (const anchor of [2015, 2018]) {
        const td = document.createElement('td');
        const v = range(anchor, year, choice);
        td.textContent = v ? nfmt(v.low) + '–' + nfmt(v.high) : '–';
        tr.appendChild(td);
      }
      tbody.appendChild(tr);
    }
  }

  function render() {
    const choice = select.value;
    if (!Object.hasOwn(scenarioNames, choice)) return;
    showRanges(choice);
    showTable(choice);
    if (!window.Chart) {
      status.textContent = 'Årsvärdena visas i tabellen. Diagramfunktionen kunde inte laddas.';
      return;
    }
    if (!chart) {
      chart = new Chart(canvas, {
        type: 'line',
        data: { labels, datasets: [] },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          interaction: { intersect: false, mode: 'index' },
          plugins: {
            legend: { position: 'bottom', labels: { usePointStyle: true, padding: 18 } },
            tooltip: {
              callbacks: {
                label: (context) => context.parsed.y == null ? '' :
                  context.dataset.label + ': ' + nfmt(context.parsed.y, 1) + ' (index, eget ankare = 100)'
              }
            }
          },
          scales: {
            x: { title: { display: true, text: 'År – separat bakåträkning' },
              ticks: { maxRotation: 0, autoSkip: true, maxTicksLimit: 9 } },
            y: { title: { display: true, text: 'Index · eget ankare = 100' },
              suggestedMin: 65, suggestedMax: 101 }
          }
        }
      });
    }
    chart.data.datasets = [makeSeries(2015, choice), makeSeries(2018, choice)];
    chart.update();
    status.textContent = scenarioNames[choice] + 't scenario · mittpunkt för antaget tillväxtintervall visas i linjerna. Min–max framgår av tabellen. Detta är inte ett konfidensintervall.';
  }

  fetch('data/biomass_full_forest_locked_anchor_backcast_275.json', { cache: 'no-store' })
    .then((response) => {
      if (!response.ok) throw new Error('Källdata kunde inte hämtas (HTTP ' + response.status + ').');
      return response.json();
    })
    .then((source) => {
      rows = validate(source);
      select.addEventListener('change', render);
      render();
    })
    .catch((error) => {
      status.textContent = 'Scenarierna kan inte visas: ' + error.message +
        ' Använd källänken nedan eller öppna arbetsmaterialet.';
      tbody.replaceChildren();
      const tr = document.createElement('tr');
      const td = document.createElement('td');
      td.colSpan = 3;
      td.textContent = 'Ingen beräkning visas när källdata saknas eller har ändrats.';
      tr.appendChild(td);
      tbody.appendChild(tr);
      select.disabled = true;
    });
})();
