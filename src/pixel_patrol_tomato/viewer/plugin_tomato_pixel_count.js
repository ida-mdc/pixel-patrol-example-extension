/** Tomato Coverage widget - average tomato pixel count per season. */

const SEASON_ORDER = ['spring', 'summer', 'autumn', 'winter'];

async function queryCoverage(ctx) {
  const { andWhere, groupExpr } = ctx.sql;
  return ctx.queryRows(`
    SELECT
      "season" AS season,
      ${groupExpr()},
      AVG("n_tomato_pixels") AS avg_pixels,
      SUM(CASE WHEN "n_tomato_pixels" = 0 THEN 1 ELSE 0 END) AS n_empty
    FROM pp_data
    ${andWhere(ctx.where, '"season" IS NOT NULL AND "n_tomato_pixels" IS NOT NULL')}
    GROUP BY 1, 2
  `);
}

function buildTraces(rows, seasons, ctx, { mini = false } = {}) {
  const byKey = new Map(rows.map(r => [`${r.season}|${r.__group__}`, Number(r.avg_pixels)]));
  return ctx.plot.groupedBarTraces(seasons, (s, g) => byKey.get(`${s}|${g}`) ?? 0, { mini });
}

export default {
  id: 'tomato-by-season',
  label: 'Tomato Coverage',
  group: 'Tomato Harvest',
  scope: 'image',
  info: 'Average tomato pixel count per season.',

  requires(schema) {
    return ['season', 'n_tomato_pixels'].every(c => schema.allCols.includes(c));
  },

  async render(container, ctx) {
    const rows = await queryCoverage(ctx);
    if (!rows.length) {
      container.textContent = 'No tomato data available.';
      return;
    }

    const seasons = SEASON_ORDER.filter(s => rows.some(r => r.season === s));
    ctx.plot.append(container, buildTraces(rows, seasons, ctx), {
      title: { text: 'Average Tomato Coverage by Season' },
      barmode: 'group',
      height: 380,
      xaxis: { title: 'Season', categoryorder: 'array', categoryarray: seasons },
      yaxis: { title: 'Tomato pixels (mean)', rangemode: 'tozero' },
    });

    const nEmpty = rows.reduce((acc, r) => acc + Number(r.n_empty), 0);
    if (nEmpty > 0) {
      ctx.plot.prependWarning(container, {
        level: 'yellow',
        html: `<strong>${nEmpty}</strong> image${nEmpty === 1 ? '' : 's'} had no tomato pixels detected.`,
      });
    }
  },

  // Shown on the widget's tile in Overview mode.

  async overviewMessage(ctx) {
    const { andWhere } = ctx.sql;
    const rows = await ctx.queryRows(`
      SELECT
        "season" AS season,
        AVG("n_tomato_pixels") AS avg_pixels,
        SUM(CASE WHEN "n_tomato_pixels" = 0 THEN 1 ELSE 0 END) AS n_empty
      FROM pp_data
      ${andWhere(ctx.where, '"season" IS NOT NULL AND "n_tomato_pixels" IS NOT NULL')}
      GROUP BY 1
    `);
    if (!rows.length) return null;

    const top = rows.reduce((a, b) => (Number(b.avg_pixels) > Number(a.avg_pixels) ? b : a));
    const season = ctx.plot.escapeHtml(top.season);
    const nEmpty = rows.reduce((acc, r) => acc + Number(r.n_empty), 0);
    if (nEmpty > 0) {
      return {
        text: `<strong>${nEmpty}</strong> image${nEmpty === 1 ? '' : 's'} with no tomatoes; <strong>${season}</strong> has the most.`,
        warning: true,
      };
    }
    return `<strong>${season.charAt(0).toUpperCase() + season.slice(1)}</strong> has the most tomatoes.`;
  },

  async overviewPlot(container, ctx) {
    const rows = await queryCoverage(ctx);
    if (!rows.length) return false;

    const seasons = SEASON_ORDER.filter(s => rows.some(r => r.season === s));
    ctx.plot.appendMini(container, buildTraces(rows, seasons, ctx, { mini: true }), {
      barmode: 'group',
      xaxis: { categoryorder: 'array', categoryarray: seasons },
    });
  },
};