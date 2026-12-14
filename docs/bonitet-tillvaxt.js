/* PR321. VERIFIED EPSG:3006 25m source aggregation -> fully transformed
 * EPSG:4326 VECTOR squares; Leaflet displays those in EPSG:3857.
 * Do NOT use transformed raster bounds as substitutes for raster reprojection.
 * Colored 20km blocks are not forest-cover polygons or an annual-growth raster.
 */
(() => {
  'use strict';
  const pageStatus = document.getElementById('growthStatus');
  const tableStatus = document.getElementById('growthTableStatus');
  const rowsEl = document.getElementById('growthRows');
  const selector = document.getElementById('growthLayer');
  const reset = document.getElementById('growthReset');
  const legend = document.getElementById('growthLegend');
  if (!pageStatus || !rowsEl || !selector || !legend) return;

  const expectedStatus =
    'VERIFIED_20KM_BLOCK_SIS_BONITET_REFERENCE_AND_NORRBOTTEN_GROWTH_321_NOT_PHYSICAL_GROWTH';
  const format2 = n => typeof n === 'number' && Number.isFinite(n)
    ? n.toLocaleString('sv-SE', {minimumFractionDigits: 2, maximumFractionDigits: 2}) : 'saknas';
  const format1 = n => typeof n === 'number' && Number.isFinite(n)
    ? n.toLocaleString('sv-SE', {minimumFractionDigits: 1, maximumFractionDigits: 1}) : 'saknas';
  const integer = n => n.toLocaleString('sv-SE', {maximumFractionDigits: 0});
  const map = L.map('growthMap', {preferCanvas: true, zoomControl: true});
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
    {attribution: '© OpenStreetMap-bidragsgivare', maxZoom: 16}).addTo(map);
  map.setView([65.65, 22.17], 8);
  let boundaryLayer;
  let blocksLayer;
  let contents;

  const THEMES = {
    pine_low: {name: 'Tall-SIS: lägsta villkorade bonitet', kind: 'pine',
      field: 'conditional_modelled_SIS_min_bonitet_m3sk_ha_year', type: 'bonitet'},
    pine_high: {name: 'Tall-SIS: högsta villkorade bonitet', kind: 'pine',
      field: 'conditional_modelled_SIS_max_bonitet_m3sk_ha_year', type: 'bonitet'},
    spruce_low: {name: 'Gran-SIS: lägsta villkorade bonitet', kind: 'spruce',
      field: 'conditional_modelled_SIS_min_bonitet_m3sk_ha_year', type: 'bonitet'},
    spruce_high: {name: 'Gran-SIS: högsta villkorade bonitet', kind: 'spruce',
      field: 'conditional_modelled_SIS_max_bonitet_m3sk_ha_year', type: 'bonitet'},
    pine_coverage: {name: 'Tall-SIS: giltigt H100 inom bonitetstabell', kind: 'pine',
      field: 'H100_table_coverage_percent', type: 'coverage'},
    spruce_coverage: {name: 'Gran-SIS: giltigt H100 inom bonitetstabell', kind: 'spruce',
      field: 'H100_table_coverage_percent', type: 'coverage'},
    model_delta: {name: 'SGD2 minus SLU2015 biomassa – inte tillväxt', kind: 'pine',
      field: 'original_product_difference_tTS_ha_NOT_GROWTH', type: 'delta'}
  };
  const PALETTES = {
    bonitet: {
      breaks: [1, 2, 3, 4, 5, 6, Infinity],
      colors: ['#eff3e1', '#cfe5ab', '#a8d09c', '#75b99f', '#3b988e', '#267280', '#164f60'],
      labels: ['<1', '1–2', '2–3', '3–4', '4–5', '5–6', '≥6'],
      units: 'm³sk/ha/år'
    },
    coverage: {
      breaks: [20, 40, 60, 75, 85, 95, Infinity],
      colors: ['#f0e2d5', '#e7ccae', '#e5b07c', '#bcac7c', '#81ae89', '#4b947f', '#1d6959'],
      labels: ['<20 %', '20–40 %', '40–60 %', '60–75 %', '75–85 %', '85–95 %', '≥95 %'],
      units: 'procent'
    },
    delta: {
      breaks: [-10, -5, -1, 1, 5, 10, Infinity],
      colors: ['#2b6497', '#72a9c7', '#bfd9e7', '#f1ede5', '#efc39c', '#d98265', '#a64540'],
      labels: ['<−10', '−10 till −5', '−5 till −1', '−1 till +1',
               '+1 till +5', '+5 till +10', '≥+10'],
      units: 'ton TS/ha – inte tillväxt'
    }
  };

  function getValue(feature, theme) {
    return feature.properties[theme.kind][theme.field];
  }
  function fillColor(value, theme) {
    if (value === null || typeof value !== 'number' || !Number.isFinite(value)) return '#a9b5b4';
    const palette = PALETTES[theme.type];
    const index = palette.breaks.findIndex(boundary => value < boundary);
    return palette.colors[index < 0 ? palette.colors.length - 1 : index];
  }
  function appendLegend(theme) {
    legend.replaceChildren();
    const p = PALETTES[theme.type];
    const head = document.createElement('span');
    head.textContent = theme.name + ' (' + p.units + '):';
    head.style.fontWeight = '700';
    legend.appendChild(head);
    p.colors.forEach((color, i) => {
      const entry = document.createElement('span');
      const square = document.createElement('i');
      square.style.backgroundColor = color;
      entry.appendChild(square);
      entry.appendChild(document.createTextNode(p.labels[i]));
      legend.appendChild(entry);
    });
    const missing = document.createElement('span');
    const mbox = document.createElement('i');
    mbox.style.backgroundColor = '#a9b5b4';
    missing.appendChild(mbox);
    missing.appendChild(document.createTextNode('Saknas / utanför tabell'));
    legend.appendChild(missing);
  }
  function popupHtml(feature, theme) {
    const p = feature.properties;
    const k = p[theme.kind];
    const label = theme.kind === 'pine' ? 'Tall-SIS' : 'Gran-SIS';
    const eligible = k.H100_table_eligible_cells;
    const lo = k.conditional_modelled_SIS_min_bonitet_m3sk_ha_year;
    const hi = k.conditional_modelled_SIS_max_bonitet_m3sk_ha_year;
    return '<strong>Geografiskt block ' + p.id + '</strong>' +
      '<div>Låst skogspopulation: <strong>' + integer(p.locked_forest_cells) +
      ' celler</strong> (' + format1(p.locked_forest_area_ha) + ' ha)</div>' +
      '<div>' + label + ': <strong>' + integer(eligible) + '</strong> celler med giltig tabellbonitet' +
      ' (' + format1(k.H100_table_coverage_percent) + ' %)</div>' +
      '<div>Villkorad potential: <strong>' + format2(lo) + '–' + format2(hi) +
      '</strong> m³sk/ha och år, endast tabelltäckta celler</div>' +
      '<div>SGD2 − SLU2015: <strong>' +
      format2(k.original_product_difference_tTS_ha_NOT_GROWTH) +
      '</strong> ton TS/ha <strong>(inte uppmätt tillväxt)</strong></div>' +
      (p.edge_block_fewer_than_1000_forest_cells
        ? '<div><strong>Observera:</strong> färre än 1 000 skogsceller i kantblock.</div>'
        : '') +
      '<div style="font-size:.87em">Rutan omfattar även områden utan ingående skogsceller; färgen är endast ett blockaggregat.</div>';
  }
  function tableRow(p, theme) {
    const k = p[theme.kind];
    const tr = document.createElement('tr');
    const cells = [
      p.id,
      integer(p.locked_forest_cells),
      format1(p.locked_forest_area_ha),
      format1(k.H100_table_coverage_percent) + ' %',
      format2(k.conditional_modelled_SIS_min_bonitet_m3sk_ha_year) + '–' +
        format2(k.conditional_modelled_SIS_max_bonitet_m3sk_ha_year),
      format2(k.original_product_difference_tTS_ha_NOT_GROWTH)
    ];
    cells.forEach((value, i) => {
      const cell = document.createElement(i === 0 ? 'th' : 'td');
      cell.textContent = value;
      tr.appendChild(cell);
    });
    if (p.edge_block_fewer_than_1000_forest_cells) {
      tr.title = 'Kantblock med färre än 1 000 låsta skogsceller';
    }
    return tr;
  }

  function show() {
    if (!contents) return;
    const mode = THEMES[selector.value] || THEMES.pine_low;
    if (blocksLayer) map.removeLayer(blocksLayer);
    blocksLayer = L.geoJSON(contents.geojson_blocks, {
      style(feature) {
        const small = feature.properties.edge_block_fewer_than_1000_forest_cells;
        return {
          color: small ? '#625a49' : '#35584d', weight: small ? 1.4 : 1,
          dashArray: small ? '4,4' : null,
          fillColor: fillColor(getValue(feature, mode), mode),
          fillOpacity: small ? .43 : .65
        };
      },
      onEachFeature(feature, layer) {
        layer.bindPopup(popupHtml(feature, mode), {maxWidth: 350});
        layer.on('mouseover', () => layer.setStyle({weight: 3}));
        layer.on('mouseout', () => blocksLayer.resetStyle(layer));
      }
    }).addTo(map);
    if (boundaryLayer) boundaryLayer.bringToFront();
    appendLegend(mode);
    rowsEl.replaceChildren();
    contents.geojson_blocks.features.forEach(f => rowsEl.appendChild(tableRow(f.properties, mode)));
    const o = contents.overview_each_SIS_map_separately[mode.kind];
    const activeLabel = mode.kind === 'pine' ? 'Tall-SIS' : 'Gran-SIS';
    tableStatus.textContent = integer(contents.number_source_20km_blocks) +
      ' verifierade 20 km-block · ' + activeLabel + ' · ' +
      integer(o.H100_table_eligible_cells) + ' giltiga celler inom bonitetstabellen (' +
      format1(o.H100_table_coverage_percent) + ' % av den låsta skogspopulationen).';
    pageStatus.textContent = 'Verifierad analys från PR #317 och PR #320: ' +
      integer(contents.original_locked_forest_cells) +
      ' gemensamma skogsceller. Aktuell färgskala: ' + mode.name + '.';
  }

  function showSourceCohortSummary(d) {
    const parent = document.getElementById('growthDerivedStats');
    if (!parent) return;
    parent.replaceChildren();
    for (const [kind,label] of [['pine','Tall-SIS'],['spruce','Gran-SIS']]) {
      const o = d.overview_each_SIS_map_separately[kind];
      if (!o || o.locked_cells !== 1286044 ||
          o.actual_Lulea_mean_bonitet !== false ||
          o.exact_national_regional_population_match !== false)
        throw Error('Bonitetens metodgrind saknas i den verifierade källfilen');
      const card = document.createElement('div');
      card.className = 'source-stat';
      const metric = document.createElement('strong');
      metric.textContent = format2(o.conditional_site_bonitet_min_m3sk_ha_year) +
        '–' + format2(o.conditional_site_bonitet_max_m3sk_ha_year);
      const heading = document.createElement('span');
      heading.textContent = label + ': villkorad tabellbonitet (m³sk/ha och år)';
      const note = document.createElement('small');
      note.textContent = 'Endast ' + integer(o.H100_table_eligible_cells) +
        ' celler (' + format1(o.H100_table_coverage_percent) +
        ' %) inom tabellintervallet. Inte observerad beståndstillväxt.';
      card.append(metric, heading, note);
      parent.appendChild(card);
    }
  }

  function validate(d) {
    if (!d || d.status !== expectedStatus || d.analysis_native_grid_crs !== 'EPSG:3006' ||
        d.analysis_native_cell_m !== 25 || d.map_vector_crs !== 'EPSG:4326' ||
        d.leaflet_display_crs !== 'EPSG:3857' ||
        d.original_locked_forest_cells !== 1286044 ||
        d.no_volume_to_dry_biomass_conversion !== true ||
        d.new_V4_authorized !== false ||
        d.grid_20km_squares_are_not_forest_cover_or_exact_municipal_outline !== true ||
        d.SIS_maps_are_two_descriptions_of_same_1286044_cells_not_distinct_forests !== true)
      throw Error('Obligatorisk källproveniens, CRS eller fysisk begränsning är inte verifierad');
    const geo = d.geojson_blocks;
    if (!geo || geo.type !== 'FeatureCollection' || !Array.isArray(geo.features) ||
        geo.features.length !== d.number_source_20km_blocks || geo.features.length < 12)
      throw Error('Aggregerade originalblock saknas');
    let n = 0;
    for (const f of geo.features) {
      const p = f.properties;
      if (!p || !f.geometry || f.geometry.type !== 'Polygon' ||
          !Number.isInteger(p.locked_forest_cells) ||
          p.locked_forest_cells <= 0 ||
          p.pine.locked_cells !== p.locked_forest_cells ||
          p.spruce.locked_cells !== p.locked_forest_cells) {
        throw Error('Oförenlig skogspopulation i geografiskt block');
      }
      n += p.locked_forest_cells;
    }
    if (n !== d.original_locked_forest_cells) throw Error('Den låsta populationen summerar inte');
  }

  selector.addEventListener('change', show);
  reset.addEventListener('click', () => {
    if (boundaryLayer && boundaryLayer.getBounds().isValid()) {
      map.fitBounds(boundaryLayer.getBounds(), {padding: [20, 20]});
    } else if (blocksLayer) {
      map.fitBounds(blocksLayer.getBounds(), {padding: [20, 20]});
    }
  });

  // Even if the source-result map has not been published yet, the verified
  // EPSG:4326 Lulea working boundary remains available to the user.
  fetch('data/lulea_boundary.geojson', {cache: 'no-store'})
    .then(r => {if (!r.ok) throw Error('Kommungräns saknas'); return r.json();})
    .then(boundary => {
      if (boundary.crs?.properties?.name !== 'EPSG:4326') {
        throw Error('Arbetsgränsens koordinatsystem är inte EPSG:4326');
      }
      boundaryLayer = L.geoJSON(boundary, {
        style: {color: '#1d433b', weight: 2.8, fill: false, opacity: .9}
      }).addTo(map);
      if (boundaryLayer.getBounds().isValid()) map.fitBounds(boundaryLayer.getBounds());
    })
    .catch(error => {
      pageStatus.textContent = 'Arbetsgräns: ' + error.message +
        '. Kartlagret kan fortfarande visas om datablocken finns.';
      pageStatus.classList.add('warning');
    });

  fetch('data/bonitet_growth_reference_321.json', {cache: 'no-store'})
    .then(r => {
      if (!r.ok) throw Error('Den verifierade geografiska källfilen är inte publicerad ännu (HTTP ' + r.status + ')');
      return r.json();
    })
    .then(data => {
      validate(data);
      showSourceCohortSummary(data);
      contents = data;
      show();
    })
    .catch(error => {
      pageStatus.textContent = error.message + '. Se källkörningen #321 i GitHub Actions.';
      pageStatus.classList.add('warning');
      tableStatus.textContent = 'Ingen rasterbaserad SIS-karta visas utan ett verifierat och publicerat GIS-aggregat.';
    });
})();