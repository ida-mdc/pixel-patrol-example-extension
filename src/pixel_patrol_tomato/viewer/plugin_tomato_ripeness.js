/** Tomato Ripeness widget - share of unripe, midripe, and ripe tomato pixels per season. */

const SEASON_ORDER = ['spring', 'summer', 'autumn', 'winter'];

const RIPENESS = [
  { key: 'unripe',  label: 'Unripe',  color: '#5a9e49' },
  { key: 'midripe', label: 'Midripe', color: '#e7ad38' },
  { key: 'ripe',    label: 'Ripe',    color: '#d84a3a' },
];

function buildRipenessTraces(rows, seasons, { mini = false } = {}) {
  const bySeason = new Map(rows.map(r => [r.season, r]));
  return RIPENESS.map(({ key, label, color }) => ({
    type: 'bar',
    name: label,
    x: seasons,
    y: seasons.map(s => {
      const r = bySeason.get(s);
      if (!r) return 0;
      const sum = Number(r.unripe) + Number(r.midripe) + Number(r.ripe);
      return sum > 0 ? (100 * Number(r[key])) / sum : 0;
    }),
    marker: { color },
    ...(mini
      ? { hoverinfo: 'skip' }
      : { hovertemplate: '%{x} — %{fullData.name}: %{y:.1f}%<extra></extra>' }),
  }));
}

export default {
  id: 'tomato-ripeness-by-season',
  label: 'Tomato Ripeness',
  group: 'Tomato Harvest',
  scope: 'image',
  info: 'Share of unripe, midripe, and ripe tomato pixels per season.',

  requires(schema) {
    return [
      'season',
      'n_unripe_pixels',
      'n_midripe_pixels',
      'n_ripe_pixels',
      'n_tomato_pixels',
    ].every(c => schema.allCols.includes(c));
  },

  async render(container, ctx) {
    const { andWhere, groupExpr } = ctx.sql;
    const rows = await ctx.queryRows(`
      SELECT
        "season"                AS season,
        ${groupExpr()},
        SUM("n_unripe_pixels")  AS unripe,
        SUM("n_midripe_pixels") AS midripe,
        SUM("n_ripe_pixels")    AS ripe
      FROM pp_data
      ${andWhere(ctx.where, '"season" IS NOT NULL')}
      GROUP BY 1, 2
    `);
    if (!rows.length) {
      container.textContent = 'No tomato ripeness data available.';
      return;
    }

    const seasons = SEASON_ORDER.filter(s => rows.some(r => r.season === s));
    const groups = ctx.groups.filter(g => rows.some(r => r.__group__ === g));

    ctx.plot.appendMany(
      container,
      groups.map((group, i) => ({
        traces: buildRipenessTraces(rows.filter(r => r.__group__ === group), seasons),
        layout: {
          title: { text: groups.length > 1 ? ctx.groupLabel(group) : 'Tomato Ripeness by Season' },
          barmode: 'stack',
          height: 360,
          showlegend: i === groups.length - 1,
          xaxis: { title: 'Season', categoryorder: 'array', categoryarray: seasons },
          yaxis: { title: 'Ripeness (%)', range: [0, 100] },
        },
        divStyle: 'flex:1 1 320px;min-width:0',
      })),
    );
  },

  async overviewMessage(ctx) {
    const { andWhere } = ctx.sql;
    const rows = await ctx.queryRows(`
      SELECT
        "season"               AS season,
        SUM("n_ripe_pixels")   AS ripe,
        SUM("n_tomato_pixels") AS total
      FROM pp_data
      ${andWhere(ctx.where, '"season" IS NOT NULL AND "n_tomato_pixels" IS NOT NULL')}
      GROUP BY 1
    `);

    const shares = rows
      .filter(r => Number(r.total) > 0)
      .map(r => ({ season: r.season, share: Number(r.ripe) / Number(r.total) }));
    if (!shares.length) return null;

    const top = shares.reduce((a, b) => (b.share > a.share ? b : a));
    return `In <strong>${ctx.plot.escapeHtml(top.season)}</strong>, the highest share of tomatoes are ripe.`;
  },

  async overviewPlot(container, ctx) {
    const { andWhere } = ctx.sql;
    const rows = await ctx.queryRows(`
      SELECT
        "season"                AS season,
        SUM("n_unripe_pixels")  AS unripe,
        SUM("n_midripe_pixels") AS midripe,
        SUM("n_ripe_pixels")    AS ripe
      FROM pp_data
      ${andWhere(ctx.where, '"season" IS NOT NULL')}
      GROUP BY 1
    `);
    if (!rows.length) return false;

    const seasons = SEASON_ORDER.filter(s => rows.some(r => r.season === s));
    ctx.plot.appendMini(container, buildRipenessTraces(rows, seasons, { mini: true }), {
      barmode: 'stack',
      xaxis: { categoryorder: 'array', categoryarray: seasons },
      yaxis: { range: [0, 100] },
      showlegend: false,
    });
  },
};