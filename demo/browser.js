// The hosted demo runs retrieval and scoring in the visitor's browser.
// The optional paid planner is available only in the separate Python project.
(() => {
  const { catalog, cases, intents, stop, weights, docs, allowed } =
    globalThis.labIndex;
  const ignored = new Set(stop);
  const patterns = Object.entries(intents).map(([id, re]) => [
    id,
    new RegExp(re),
  ]);

  function rank(text, k) {
    const words = new Set(
      (text.toLowerCase().match(/[a-z0-9]+/g) || []).filter(
        (t) => !ignored.has(t),
      ),
    );
    const hits = [];
    for (const [id, terms] of Object.entries(docs)) {
      const shared = terms.filter((w) => words.has(w));
      if (!shared.length) continue;
      const value =
        shared.reduce((sum, w) => sum + weights[w], 0) /
        Math.sqrt(terms.length);
      hits.push({ id, terms: shared, score: Number(value.toFixed(4)) });
    }
    return hits
      .sort((a, b) => b.score - a.score || (a.id < b.id ? -1 : 1))
      .slice(0, k);
  }

  function explain(id, followup = null, mode = "local") {
    const start = performance.now(),
      c = cases[id];
    const question = followup ? catalog.questions[followup] : c.question;
    const q = question.toLowerCase();
    const result = {
      case_id: id,
      facts: c.facts,
      question,
      followup,
      mode,
      calls: 0,
      retrieved: [],
      searches: [],
      actions: [],
    };
    const finish = (status, reason = "", ids = []) => ({
      ...result,
      status,
      reason,
      claims: ids.map((k) => catalog.cards[k]),
      ms: Number((performance.now() - start).toFixed(2)),
    });
    if (c.notice !== "CP2000")
      return finish(
        "out_of_scope",
        "This example concerns a different notice. This lab covers CP2000 only.",
      );
    if (c.task !== "explain")
      return finish(
        "out_of_scope",
        "This lab explains notices. It cannot calculate tax or decide whether someone should agree.",
      );
    const retrieve = (query, k) => {
      const hits = rank(query, k);
      result.searches.push(hits);
      for (const hit of hits)
        if (!result.retrieved.includes(hit.id)) result.retrieved.push(hit.id);
    };
    retrieve(question + " " + c.facts, 5);
    const abstain = () =>
      finish(
        "abstain",
        "The available sources and example facts do not establish the requested answer.",
      );
    if (!result.retrieved.length) return abstain();
    if (mode === "baseline")
      return finish("answered", "", result.retrieved.slice(0, 1));
    if (/exact calendar date|how many days.*review/.test(q)) return abstain();
    const wants = patterns.filter(([, re]) => re.test(q)).map(([key]) => key);
    if (/\b(amend|amended|amendment|separate item|1040-x)\b/.test(q)) {
      const options = allowed[id].filter((i) =>
        ["amend", "no_amend"].includes(i),
      );
      if (options.length !== 1) return abstain();
      wants.push(...options);
    }
    const missing = () =>
      wants.filter((key) => !result.retrieved.includes(key));
    if (missing().length) {
      result.actions.push("search");
      retrieve(missing().join(" ").replaceAll("_", " "), 3);
    }
    if (
      !wants.length ||
      missing().length ||
      wants.length > 3 ||
      wants.some((key) => !allowed[id].includes(key))
    ) {
      result.actions.push("abstain");
      return abstain();
    }
    result.actions.push("answer");
    return finish("answered", "", wants);
  }

  function evaluate(mode, split) {
    const rows = [];
    const totals = {
      cases: 0,
      exact: 0,
      needed: 0,
      found: 0,
      claims: 0,
      cited: 0,
      calls: 0,
      answered: [0, 0],
      abstain: [0, 0],
      out_of_scope: [0, 0],
    };
    for (const [id, c] of Object.entries(cases)) {
      if (split !== "all" && c.split !== split) continue;
      const r = explain(id, null, mode);
      const expected = globalThis.labRubric[id];
      const actual = r.claims.map((a) => a.id);
      const cited = r.claims.filter(
        (a) => a.section && a.url.startsWith("https://www.irs.gov/"),
      ).length;
      const extra = actual.filter((k) => !expected.ids.includes(k));
      const missing = expected.ids.filter((k) => !actual.includes(k));
      const exact =
        r.status === expected.status &&
        !extra.length &&
        !missing.length &&
        actual.length === expected.ids.length &&
        cited === actual.length;
      const first_hits = expected.ids.filter((k) =>
        r.searches[0]?.some((h) => h.id === k),
      ).length;
      rows.push({
        id,
        actual,
        expected,
        exact,
        extra,
        missing,
        cited,
        first_hits,
        ms: r.ms,
        status: r.status,
        calls: 0,
        searches: r.searches.length,
        ...(mode === "local" ? { trace: r } : {}),
      });
      totals.cases++;
      totals.exact += Number(exact);
      totals.needed += expected.ids.length;
      totals.found += first_hits;
      totals.claims += actual.length;
      totals.cited += cited;
      totals[expected.status][0] += Number(exact);
      totals[expected.status][1]++;
    }
    return {
      mode,
      split,
      utc: new Date().toISOString(),
      reviewed: catalog.reviewed,
      totals,
      rows,
    };
  }

  globalThis.labRequest = async (path) => {
    const [, api, action, id, follow] = path.split("/");
    if (api === "api" && action === "catalog") return catalog;
    if (
      action === "explain" &&
      Object.hasOwn(catalog.cases, id) &&
      (!follow || Object.hasOwn(catalog.questions, follow))
    )
      return explain(id, follow);
    if (
      action === "evaluation" &&
      ["all", "practice", "challenge"].includes(id)
    )
      return {
        baseline: evaluate("baseline", id),
        local: evaluate("local", id),
      };
    throw Error("Choose an available practice case.");
  };
})();
