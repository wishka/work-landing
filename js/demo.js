// Дашборд «Демо»: читает JSON-выгрузки витрин moex-dwh с GitHub Pages.
// Все тексты из данных (названия, заголовки новостей) вставляются через textContent.
(function () {
  "use strict";

  // Где лежат данные. Для локальной проверки: demo.html?data=/path/to/data/
  const DEFAULT_DATA = "https://wishka.github.io/moex-dwh/data/";
  const DATA = (function () {
    const p = new URLSearchParams(location.search).get("data");
    return p && /^(https:\/\/|\/|\.\/)/.test(p) ? p.replace(/\/?$/, "/") : DEFAULT_DATA;
  })();
  const SVG_NS = "http://www.w3.org/2000/svg";

  const state = { overview: [], prices: {}, market: [], days: 365, sortKey: "return_ytd", sortAsc: false, selected: null };

  // ---------- язык ----------
  const LANG = (document.documentElement.lang || "ru").slice(0, 2);
  const LOCALE = { ru: "ru-RU", en: "en-GB", ja: "ja-JP", ko: "ko-KR", zh: "zh-CN" }[LANG] || "ru-RU";
  const T = {
    ru: { noData: "Нет данных за период", updated: "обновлено", tradeDate: "торги на", warehouse: "хранилище", tests: "dbt-тесты",
          rows: "строк в факте дневных цен", up: "бумаг выросли за последний день", mentions: "упоминаний компаний в новостях",
          build: "время dbt build", sec: " с", price: "Цена", noNews: "За последние дни упоминаний не найдено.", unavailable: "Данные пока недоступны" },
    en: { noData: "No data for this period", updated: "updated", tradeDate: "trading day", warehouse: "warehouse", tests: "dbt tests",
          rows: "rows in the daily price fact", up: "stocks rose on the last day", mentions: "company mentions in the news",
          build: "dbt build time", sec: " s", price: "Price", noNews: "No mentions in the last few days.", unavailable: "Data not available yet" },
    ja: { noData: "この期間のデータはありません", updated: "更新", tradeDate: "取引日", warehouse: "DWH", tests: "dbtテスト",
          rows: "日次価格ファクトの行数", up: "直近取引日に上昇した銘柄", mentions: "ニュースでの企業言及数",
          build: "dbt build 所要時間", sec: " 秒", price: "株価", noNews: "直近の言及はありません。", unavailable: "データはまだありません" },
    ko: { noData: "이 기간의 데이터가 없습니다", updated: "갱신", tradeDate: "거래일", warehouse: "웨어하우스", tests: "dbt 테스트",
          rows: "일별 가격 팩트 행 수", up: "최근 거래일 상승 종목", mentions: "뉴스 속 기업 언급 수",
          build: "dbt build 소요 시간", sec: "초", price: "주가", noNews: "최근 언급이 없습니다.", unavailable: "아직 데이터가 없습니다" },
    zh: { noData: "该期间没有数据", updated: "更新于", tradeDate: "交易日", warehouse: "数据仓库", tests: "dbt 测试",
          rows: "日价格事实表行数", up: "最近交易日上涨的股票", mentions: "新闻中的公司提及次数",
          build: "dbt build 耗时", sec: " 秒", price: "股价", noNews: "最近没有提及。", unavailable: "暂无数据" },
  }[LANG] || {};
  // Названия и секторы в данных — на русском; для других языков переводим здесь
  const NAMES = {
    en: { SBER: "Sberbank", VTBR: "VTB Bank", MOEX: "Moscow Exchange", GAZP: "Gazprom", LKOH: "Lukoil", ROSN: "Rosneft",
          NVTK: "Novatek", TATN: "Tatneft", GMKN: "Nornickel", PLZL: "Polyus", CHMF: "Severstal", ALRS: "Alrosa",
          YDEX: "Yandex", MTSS: "MTS", MGNT: "Magnit", AFLT: "Aeroflot" },
    ja: { SBER: "ズベルバンク", VTBR: "VTB銀行", MOEX: "モスクワ取引所", GAZP: "ガスプロム", LKOH: "ルクオイル", ROSN: "ロスネフチ",
          NVTK: "ノヴァテク", TATN: "タトネフチ", GMKN: "ノリリスク・ニッケル", PLZL: "ポリュス", CHMF: "セヴェルスターリ", ALRS: "アルロサ",
          YDEX: "ヤンデックス", MTSS: "MTS", MGNT: "マグニト", AFLT: "アエロフロート" },
    ko: { SBER: "스베르방크", VTBR: "VTB 은행", MOEX: "모스크바 거래소", GAZP: "가스프롬", LKOH: "루코일", ROSN: "로스네프트",
          NVTK: "노바텍", TATN: "타트네프트", GMKN: "노르니켈", PLZL: "폴류스", CHMF: "세베르스탈", ALRS: "알로사",
          YDEX: "얀덱스", MTSS: "MTS", MGNT: "마그니트", AFLT: "아에로플로트" },
    zh: { SBER: "俄罗斯联邦储蓄银行", VTBR: "俄罗斯外贸银行", MOEX: "莫斯科交易所", GAZP: "俄罗斯天然气工业", LKOH: "卢克石油", ROSN: "俄罗斯石油",
          NVTK: "诺瓦泰克", TATN: "鞑靼石油", GMKN: "诺里尔斯克镍业", PLZL: "极地黄金", CHMF: "北方钢铁", ALRS: "阿尔罗萨",
          YDEX: "Yandex", MTSS: "MTS", MGNT: "Magnit", AFLT: "俄罗斯航空" },
  };
  const SECTORS = {
    en: { "Финансы": "Financials", "Нефть и газ": "Oil & gas", "Металлы и добыча": "Metals & mining", "Технологии": "Technology",
          "Телеком": "Telecom", "Потребительский сектор": "Consumer", "Транспорт": "Transport" },
    ja: { "Финансы": "金融", "Нефть и газ": "石油・ガス", "Металлы и добыча": "金属・鉱業", "Технологии": "テクノロジー",
          "Телеком": "通信", "Потребительский сектор": "消費財", "Транспорт": "運輸" },
    ko: { "Финансы": "금융", "Нефть и газ": "석유·가스", "Металлы и добыча": "금속·광업", "Технологии": "기술",
          "Телеком": "통신", "Потребительский сектор": "소비재", "Транспорт": "운송" },
    zh: { "Финансы": "金融", "Нефть и газ": "石油天然气", "Металлы и добыча": "金属与采矿", "Технологии": "科技",
          "Телеком": "电信", "Потребительский сектор": "消费", "Транспорт": "交通运输" },
  };
  const nameOf = (o) => (NAMES[LANG] && NAMES[LANG][o.secid]) || o.name_ru || "";
  const sectorOf = (o) => (SECTORS[LANG] && SECTORS[LANG][o.sector]) || o.sector || "";

  // ---------- форматирование ----------
  const nf = (d) => new Intl.NumberFormat(LOCALE, { minimumFractionDigits: d, maximumFractionDigits: d });
  const fmtPrice = (v) => (v == null ? "—" : nf(v < 10 ? 3 : v < 1000 ? 2 : 0).format(v));
  const fmtPct = (v, sign = true) => (v == null ? "—" : (sign && v > 0 ? "+" : "") + nf(1).format(v * 100) + "%");
  const fmtInt = (v) => (v == null ? "—" : nf(0).format(v));
  const fmtDate = (s, opts) => new Date(s).toLocaleDateString(LOCALE, opts || { day: "numeric", month: "short", year: "numeric" });

  function el(tag, attrs, text) {
    const n = document.createElement(tag);
    if (attrs) for (const k in attrs) n.setAttribute(k, attrs[k]);
    if (text != null) n.textContent = text;
    return n;
  }
  function svg(tag, attrs) {
    const n = document.createElementNS(SVG_NS, tag);
    for (const k in attrs) n.setAttribute(k, attrs[k]);
    return n;
  }
  const safeUrl = (u) => (typeof u === "string" && /^https?:\/\//i.test(u) ? u : null);

  async function getJSON(name) {
    const r = await fetch(DATA + name + ".json", { cache: "no-cache" });
    if (!r.ok) throw new Error(name + ": " + r.status);
    return r.json();
  }

  // ---------- линейный график с перекрестием ----------
  function lineChart(host, points, fmt) {
    host.textContent = "";
    if (!points.length) {
      host.appendChild(el("div", { class: "empty" }, T.noData));
      return;
    }
    const W = host.clientWidth || 800, H = host.clientHeight || 280;
    const m = { t: 12, r: 12, b: 26, l: 56 };
    const xs = points.map((p) => p.t), ys = points.map((p) => p.v);
    const x0 = Math.min(...xs), x1 = Math.max(...xs);
    let y0 = Math.min(...ys), y1 = Math.max(...ys);
    const pad = (y1 - y0) * 0.08 || Math.abs(y1) * 0.05 || 1;
    y0 -= pad; y1 += pad;
    const X = (t) => m.l + ((t - x0) / (x1 - x0 || 1)) * (W - m.l - m.r);
    const Y = (v) => m.t + (1 - (v - y0) / (y1 - y0)) * (H - m.t - m.b);

    const s = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img" });
    const defs = svg("defs", {});
    const grad = svg("linearGradient", { id: "areaGrad", x1: 0, y1: 0, x2: 0, y2: 1 });
    grad.appendChild(svg("stop", { offset: "0%", "stop-color": "#4fd1a5", "stop-opacity": 0.18 }));
    grad.appendChild(svg("stop", { offset: "100%", "stop-color": "#4fd1a5", "stop-opacity": 0 }));
    defs.appendChild(grad);
    s.appendChild(defs);

    // сетка и подписи оси Y — 4 деления
    for (let i = 0; i <= 4; i++) {
      const v = y0 + ((y1 - y0) * i) / 4, y = Y(v);
      s.appendChild(svg("line", { x1: m.l, x2: W - m.r, y1: y, y2: y, class: "grid-line" }));
      const lab = svg("text", { x: m.l - 8, y: y + 4, "text-anchor": "end", class: "axis-label" });
      lab.textContent = fmt(v);
      s.appendChild(lab);
    }
    // подписи оси X — до 6 дат
    const ticks = Math.min(W < 520 ? 3 : 6, points.length);
    for (let i = 0; i < ticks; i++) {
      const p = points[Math.round((i * (points.length - 1)) / Math.max(1, ticks - 1))];
      const lab = svg("text", { x: X(p.t), y: H - 6, "text-anchor": i === 0 ? "start" : i === ticks - 1 ? "end" : "middle", class: "axis-label" });
      lab.textContent = fmtDate(p.t, { day: "numeric", month: "short" });
      s.appendChild(lab);
    }

    const d = points.map((p, i) => (i ? "L" : "M") + X(p.t).toFixed(1) + " " + Y(p.v).toFixed(1)).join(" ");
    s.appendChild(svg("path", { d: d + ` L${X(x1)} ${H - m.b} L${X(x0)} ${H - m.b} Z`, class: "area" }));
    s.appendChild(svg("path", { d, class: "series" }));

    const hair = svg("line", { y1: m.t, y2: H - m.b, class: "hair", visibility: "hidden" });
    const dot = svg("circle", { r: 4.5, class: "dot", visibility: "hidden" });
    s.appendChild(hair);
    s.appendChild(dot);
    host.appendChild(s);

    const tip = el("div", { class: "tooltip", hidden: "" });
    const tv = el("div", { class: "v" }), td = el("div", { class: "d" });
    tip.append(tv, td);
    host.appendChild(tip);

    function show(evt) {
      const rect = s.getBoundingClientRect();
      const px = ((evt.clientX - rect.left) / rect.width) * W;
      let lo = 0, hi = points.length - 1;
      while (hi - lo > 1) { const mid = (lo + hi) >> 1; X(points[mid].t) < px ? (lo = mid) : (hi = mid); }
      const p = Math.abs(X(points[lo].t) - px) < Math.abs(X(points[hi].t) - px) ? points[lo] : points[hi];
      const cx = X(p.t), cy = Y(p.v);
      hair.setAttribute("x1", cx); hair.setAttribute("x2", cx); hair.setAttribute("visibility", "visible");
      dot.setAttribute("cx", cx); dot.setAttribute("cy", cy); dot.setAttribute("visibility", "visible");
      tv.textContent = fmt(p.v);
      td.textContent = fmtDate(p.t);
      tip.hidden = false;
      const left = Math.min(Math.max((cx / W) * rect.width, 60), rect.width - 60);
      tip.style.left = left + "px";
      tip.style.top = (cy / H) * rect.height - 12 + "px";
    }
    function hide() { hair.setAttribute("visibility", "hidden"); dot.setAttribute("visibility", "hidden"); tip.hidden = true; }
    s.addEventListener("pointermove", show);
    s.addEventListener("pointerleave", hide);
  }

  function sparkline(series) {
    const s = svg("svg", { viewBox: "0 0 90 26", class: "spark", "aria-hidden": "true" });
    if (series.length < 2) return s;
    const vs = series.map((p) => p[1]);
    const lo = Math.min(...vs), hi = Math.max(...vs);
    const d = vs.map((v, i) => (i ? "L" : "M") + ((i / (vs.length - 1)) * 88 + 1).toFixed(1) + " " + (24 - ((v - lo) / (hi - lo || 1)) * 22).toFixed(1)).join(" ");
    s.appendChild(svg("path", { d }));
    return s;
  }

  // ---------- блоки ----------
  function renderStatus(meta) {
    const box = document.getElementById("status");
    box.textContent = "";
    const t = (meta.dbt && meta.dbt.tests) || {};
    const total = Object.values(t).reduce((a, b) => a + b, 0);
    const ok = (t.pass || 0) + (t.warn || 0);
    const items = [
      [T.updated, new Date(meta.built_at).toLocaleString(LOCALE, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })],
      [T.tradeDate, meta.last_trade_date ? fmtDate(meta.last_trade_date) : "—"],
      [T.warehouse, meta.warehouse === "snowflake" ? "Snowflake" : "DuckDB"],
      [T.tests, total ? `${ok}/${total} ✓` : "—"],
    ];
    for (const [k, v] of items) {
      const span = el("span", null, k + " ");
      span.appendChild(el("b", null, v));
      box.appendChild(span);
    }
  }

  function renderTiles(meta, overview, news) {
    const box = document.getElementById("tiles");
    box.textContent = "";
    const rc = meta.row_counts || {};
    const up = overview.filter((o) => (o.return_1d || 0) > 0).length;
    const tiles = [
      [fmtInt(rc.fct_daily_prices), T.rows],
      [`${up}/${overview.length}`, T.up],
      [fmtInt(rc.fct_news_mentions), T.mentions],
      [meta.dbt && meta.dbt.elapsed_sec != null ? meta.dbt.elapsed_sec + T.sec : "—", T.build],
    ];
    for (const [num, lbl] of tiles) {
      const c = el("div", { class: "card stat" });
      c.append(el("div", { class: "num" }, num), el("div", { class: "lbl" }, lbl));
      box.appendChild(c);
    }
  }

  function renderIndex() {
    const last = state.market.length ? new Date(state.market[state.market.length - 1].trade_date).getTime() : 0;
    const from = last - state.days * 864e5;
    const pts = state.market
      .map((r) => ({ t: new Date(r.trade_date).getTime(), v: r.equal_weight_index }))
      .filter((p) => p.t >= from && p.v != null);
    lineChart(document.getElementById("index-chart"), pts, (v) => nf(1).format(v));
  }

  function renderPrice() {
    const sec = state.overview.find((o) => o.secid === state.selected);
    const title = document.getElementById("price-title");
    title.textContent = sec ? `${sec.secid} · ${nameOf(sec)}` : T.price;
    const series = state.prices[state.selected] || [];
    const pts = series.map(([d, v]) => ({ t: new Date(d).getTime(), v })).filter((p) => p.v != null);
    lineChart(document.getElementById("price-chart"), pts, fmtPrice);
  }

  function pctCell(v) {
    const td = el("td", { class: "chg " + (v > 0 ? "up" : v < 0 ? "down" : "") }, fmtPct(v));
    return td;
  }

  function renderTable() {
    const tbody = document.querySelector("#overview tbody");
    tbody.textContent = "";
    const k = state.sortKey, dir = state.sortAsc ? 1 : -1;
    const rows = [...state.overview].sort((a, b) => {
      const x = a[k], y = b[k];
      if (x == null) return 1;
      if (y == null) return -1;
      return (typeof x === "string" ? x.localeCompare(y, LANG) : x - y) * dir;
    });
    for (const o of rows) {
      const tr = el("tr", { tabindex: "0" });
      if (o.secid === state.selected) tr.classList.add("selected");
      const name = el("td", { class: "name" });
      name.append(el("b", null, o.secid), el("span", null, nameOf(o)));
      const spark = el("td");
      spark.appendChild(sparkline((state.prices[o.secid] || []).slice(-63)));
      tr.append(
        name,
        el("td", { class: "name" }, sectorOf(o)),
        el("td", null, fmtPrice(o.close_price)),
        pctCell(o.return_1d),
        pctCell(o.return_1m),
        pctCell(o.return_ytd),
        el("td", null, fmtPct(o.volatility_30d, false)),
        el("td", null, o.dividend_yield_ltm ? fmtPct(o.dividend_yield_ltm, false) : "—"),
        el("td", null, fmtInt(o.news_mentions_7d)),
        spark
      );
      const pick = () => { state.selected = o.secid; renderTable(); renderPrice(); };
      tr.addEventListener("click", pick);
      tr.addEventListener("keydown", (e) => { if (e.key === "Enter") pick(); });
      tbody.appendChild(tr);
    }
    document.querySelectorAll("#overview th[data-key]").forEach((th) => {
      th.classList.toggle("sorted", th.dataset.key === k);
      th.classList.toggle("asc", th.dataset.key === k && state.sortAsc);
    });
  }

  function renderNews(news) {
    const ul = document.getElementById("news");
    ul.textContent = "";
    const items = (news.latest || []).slice(0, 8);
    if (!items.length) {
      ul.appendChild(el("li", { class: "muted" }, T.noNews));
      return;
    }
    for (const n of items) {
      const li = el("li");
      const url = safeUrl(n.link);
      li.appendChild(url ? el("a", { href: url, target: "_blank", rel: "noopener nofollow" }, n.title) : el("span", null, n.title));
      const meta = el("div", { class: "meta" });
      meta.appendChild(el("span", null, `${n.source} · ${new Date(/[zZ]|[+-]\d\d:?\d\d$/.test(n.published_at) ? n.published_at : n.published_at + "Z").toLocaleString(LOCALE, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })}`));
      for (const s of n.secids || []) meta.appendChild(el("span", { class: "chip" }, s));
      li.appendChild(meta);
      ul.appendChild(li);
    }
  }

  // ---------- запуск ----------
  async function init() {
    try {
      const [meta, overview, prices, market, news] = await Promise.all(
        ["meta", "overview", "prices", "market", "news"].map(getJSON)
      );
      Object.assign(state, { overview, prices, market });
      state.selected = overview.some((o) => o.secid === "SBER") ? "SBER" : overview[0] && overview[0].secid;
      renderStatus(meta);
      renderTiles(meta, overview, news);
      renderIndex();
      renderTable();
      renderPrice();
      renderNews(news);
    } catch (e) {
      console.warn("demo data unavailable:", e);
      document.getElementById("dashboard").hidden = true;
      document.getElementById("empty").hidden = false;
      document.getElementById("status").textContent = T.unavailable;
    }
  }

  document.querySelectorAll("#range button").forEach((b) =>
    b.addEventListener("click", () => {
      document.querySelectorAll("#range button").forEach((x) => x.classList.remove("active"));
      b.classList.add("active");
      state.days = +b.dataset.days;
      renderIndex();
    })
  );
  document.querySelectorAll("#overview th[data-key]").forEach((th) =>
    th.addEventListener("click", () => {
      const k = th.dataset.key;
      state.sortAsc = state.sortKey === k ? !state.sortAsc : k === "secid" || k === "sector";
      state.sortKey = k;
      renderTable();
    })
  );
  let rt;
  window.addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(() => { if (state.market.length) { renderIndex(); renderPrice(); } }, 150); });

  init();
})();
