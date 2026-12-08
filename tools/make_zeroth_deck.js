// Zeroth-review proposal deck generator - Dark Fleet Radar (22AIE312)
// Run: node tools/make_zeroth_deck.js  ->  docs/proposal-deck.pptx
// Style: clean academic, Cambria headers + Calibri body, navy/teal maritime palette,
// red reserved for dark-ship alert accents. No decorative bars/stripes.

const pptxgen = require("pptxgenjs");

const NAVY = "0B2545";      // dominant dark
const NAVY2 = "13315C";     // card on dark
const TEAL = "16697A";      // support
const TEAL_TINT = "EAF2F3"; // card tint on light
const INK = "2B2D42";       // body text
const MUTED = "5C6B73";     // captions
const RED = "D62828";       // alert accent (sparing)
const WHITE = "FFFFFF";

const HEAD = "Cambria";
const BODY = "Calibri";

const W = 10, H = 5.625; // LAYOUT_16x9 inches

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9";

// ---------- helpers ----------
function radar(slide, cx, cy, maxR, color) {
  // maritime radar motif: concentric rings + sweep
  [0.28, 0.55, 0.8, 1.0].forEach(f => {
    const r = maxR * f;
    slide.addShape("ellipse", {
      x: cx - r, y: cy - r, w: 2 * r, h: 2 * r,
      line: { color: color, width: f === 1.0 ? 1.5 : 0.75, transparency: 45 },
    });
  });
  slide.addShape("line", { x: cx - maxR, y: cy, w: 2 * maxR, h: 0, line: { color: color, width: 0.5, transparency: 60 } });
  slide.addShape("line", { x: cx, y: cy - maxR, w: 0, h: 2 * maxR, line: { color: color, width: 0.5, transparency: 60 } });
}

function lightBase(slide, kicker, title) {
  slide.background = { color: WHITE };
  slide.addText(kicker.toUpperCase(), {
    x: 0.55, y: 0.32, w: 8.9, h: 0.3, fontFace: BODY, fontSize: 10.5,
    color: TEAL, charSpacing: 3, bold: true, margin: 0,
  });
  slide.addText(title, {
    x: 0.55, y: 0.58, w: 8.9, h: 0.62, fontFace: HEAD, fontSize: 27,
    color: NAVY, bold: true, margin: 0,
  });
}

function card(slide, x, y, w, h, fill, line) {
  slide.addShape("roundRect", {
    x, y, w, h, rectRadius: 0.055, fill: { color: fill },
    line: line ? { color: line, width: 0.75 } : { type: "none" },
  });
}

function unitBadge(slide, x, y, label, color) {
  slide.addShape("ellipse", { x, y, w: 0.34, h: 0.34, fill: { color: color }, line: { type: "none" } });
  slide.addText(label, {
    x: x - 0.06, y: y - 0.02, w: 0.46, h: 0.38, align: "center", valign: "middle",
    fontFace: BODY, fontSize: 10, bold: true, color: WHITE, margin: 0,
  });
}

// ============================================================ SLIDE 1: TITLE
{
  const s = pres.addSlide();
  s.background = { color: NAVY };
  radar(s, 8.55, 1.25, 1.05, "3E6C8E");
  radar(s, 1.1, 4.9, 0.7, "27496D");

  s.addText("BIG DATA ANALYTICS  ·  22AIE312  ·  ZEROTH REVIEW PROPOSAL", {
    x: 0.7, y: 0.75, w: 8.6, h: 0.3, fontFace: BODY, fontSize: 11,
    color: "8FB3C7", charSpacing: 3, margin: 0,
  });
  s.addText("Dark Fleet Radar", {
    x: 0.7, y: 1.25, w: 8.6, h: 0.85, fontFace: HEAD, fontSize: 44, bold: true, color: WHITE, margin: 0,
  });
  s.addText([
    { text: "Global maritime intelligence & ", options: { color: "C9DDE8" } },
    { text: "dark-ship detection", options: { color: WHITE, bold: true } },
    { text: " on hundreds of millions of real AIS signals", options: { color: "C9DDE8" } },
  ], { x: 0.7, y: 2.12, w: 8.6, h: 0.55, fontFace: BODY, fontSize: 15, margin: 0 });

  card(s, 0.7, 2.85, 5.9, 1.62, NAVY2);
  s.addText("TEAM", { x: 0.95, y: 3.02, w: 2.0, h: 0.26, fontFace: BODY, fontSize: 9.5, bold: true, color: "8FB3C7", charSpacing: 2, margin: 0 });
  const team = [
    ["Butthukuri Sanaith Reddy", "roll no. ____"],
    ["(teammate 2)", "roll no. ____"],
    ["(teammate 3)", "roll no. ____"],
  ];
  team.forEach((m, i) => {
    s.addText(m[0], { x: 0.95 + i * 1.92, y: 3.32, w: 1.85, h: 0.55, fontFace: BODY, fontSize: 10.5, bold: true, color: WHITE, margin: 0, valign: "top" });
    s.addText(m[1], { x: 0.95 + i * 1.92, y: 3.78, w: 1.8, h: 0.3, fontFace: BODY, fontSize: 9, color: "8FB3C7", margin: 0, valign: "top" });
  });

  s.addText("Custom topic proposed under handout Section 4 (prior approval requested)  ·  git: github.com/Sainath-Reddy7/dark-fleet-radar", {
    x: 0.7, y: 4.85, w: 8.6, h: 0.3, fontFace: BODY, fontSize: 9.5, color: "6E8CA3", margin: 0,
  });
  s.addNotes("Introduce team. One line: vessels that switch off AIS transponders to hide illegal activity; we build the big-data platform that catches them from public archives. Custom topic approval noted per Section 4.");
}

// ============================================================ SLIDE 2: PROBLEM
{
  const s = pres.addSlide();
  lightBase(s, "1 · Problem statement", "Ships that switch off their transponders");

  const facts = [
    ["1,000+", "vessels estimated in the IMO-tracked dark fleet (2026)"],
    ["2026", "dozens of shadow-fleet tankers sanctioned by the EU; US SHADOW Fleet Sanctions Act (S.2904) introduced"],
    ["Manual", "detection today: analysts eyeballing tracks; no scalable open pipeline"],
  ];
  facts.forEach((f, i) => {
    const y = 1.42 + i * 1.02;
    card(s, 0.55, y, 4.25, 0.9, TEAL_TINT);
    s.addText(f[0], { x: 0.75, y: y + 0.08, w: 1.15, h: 0.74, fontFace: HEAD, fontSize: f[0].length > 6 ? 12 : 20, bold: true, color: TEAL, valign: "middle", margin: 0 });
    s.addText(f[1], { x: 1.95, y: y + 0.08, w: 2.7, h: 0.74, fontFace: BODY, fontSize: 10, color: INK, valign: "middle", margin: 0 });
  });

  s.addText("Research questions (testable)", { x: 5.15, y: 1.42, w: 4.3, h: 0.3, fontFace: BODY, fontSize: 12, bold: true, color: NAVY, margin: 0 });
  const rqs = [
    "RQ1  Can distributed trajectory reconstruction detect intentional AIS blackouts (>6 h offshore gaps) and loitering rendezvous across 100 M+ ping archives?",
    "RQ2  Do MLlib classifiers (bi-class SVM, logistic regression) on window-function kinematic features beat rule-based baselines on imbalanced maritime data?",
    "RQ3  Can a streaming replay flag a silent vessel within 30 s, and does PageRank expose the ports the trade network depends on most?",
  ];
  rqs.forEach((q, i) => {
    const y = 1.78 + i * 1.06;
    card(s, 5.15, y, 4.3, 0.94, "F6F7F9", "D8DEE2");
    s.addText(q, { x: 5.35, y: y + 0.06, w: 3.95, h: 0.82, fontFace: BODY, fontSize: 9.8, color: INK, valign: "middle", margin: 0 });
  });
  s.addNotes("Keep the geopolitical hook short; spend the time on why the three questions are testable: deterministic gap labels, baselines, latency target.");
}

// ============================================================ SLIDE 3: DATASET
{
  const s = pres.addSlide();
  lightBase(s, "2 · Dataset", "Danish Maritime Authority - historical AIS");

  const stats = [
    ["26", "columns per ping: MMSI, lat/lon, SOG, COG, nav status, ship type, draught, destination ..."],
    ["20 M+", "position reports per day (~0.5-0.8 GB zipped daily files)"],
    ["2006 - now", "public archive on S3 bucket aisdata.ais.dk; free, no API key (verified Dec 2026)"],
  ];
  stats.forEach((f, i) => {
    const x = 0.55 + i * 3.0;
    card(s, x, 1.4, 2.85, 1.5, TEAL_TINT);
    s.addText(f[0], { x: x + 0.18, y: 1.52, w: 2.5, h: 0.42, fontFace: HEAD, fontSize: 21, bold: true, color: TEAL, margin: 0 });
    s.addText(f[1], { x: x + 0.18, y: 1.98, w: 2.52, h: 0.85, fontFace: BODY, fontSize: 9.6, color: INK, margin: 0 });
  });

  s.addText("Scale plan (handout: prototype on a sample, then grow)", { x: 0.55, y: 3.12, w: 8.9, h: 0.28, fontFace: BODY, fontSize: 12, bold: true, color: NAVY, margin: 0 });
  const scales = [
    ["SAMPLE", "1 day", "~20 M rows, 0.6 GB", "Docker cluster dev"],
    ["SUBSET", "1 week", "~140 M rows, ~4 GB", "scale run + timing"],
    ["FULL", "1 month", "~600 M+ rows, ~17 GB", "largest hardware allows"],
  ];
  scales.forEach((t, i) => {
    const x = 0.55 + i * 3.0;
    card(s, x, 3.46, 2.85, 1.06, i === 2 ? NAVY : "F6F7F9", i === 2 ? undefined : "D8DEE2");
    const fg = i === 2 ? WHITE : INK, sub = i === 2 ? "AFC6D6" : MUTED;
    s.addText(t[0] + "  ·  " + t[1], { x: x + 0.18, y: 3.56, w: 2.5, h: 0.3, fontFace: BODY, fontSize: 11, bold: true, color: i === 2 ? WHITE : TEAL, margin: 0 });
    s.addText(t[2], { x: x + 0.18, y: 3.86, w: 2.5, h: 0.26, fontFace: BODY, fontSize: 10, color: fg, margin: 0 });
    s.addText(t[3], { x: x + 0.18, y: 4.12, w: 2.5, h: 0.26, fontFace: BODY, fontSize: 9, color: sub, margin: 0 });
  });

  s.addText("Dirty-data story (why cleaning is real work): ';'/',' delimiters, decimal commas, dd/MM/yyyy timestamps, duplicate reports from overlapping base stations.  Licence: free public vessel telemetry - not personal data; DMA cited; no raw data in Git.", {
    x: 0.55, y: 4.72, w: 8.9, h: 0.62, fontFace: BODY, fontSize: 9.5, color: MUTED, margin: 0,
  });
  s.addNotes("Verified this week: S3 listing works, daily zips exist since Mar 2024 (monthly before). Sample row counts to be confirmed on first download for slide 3 of mid-review.");
}

// ============================================================ SLIDE 4: WHY BIG DATA
{
  const s = pres.addSlide();
  lightBase(s, "3 · Why big data", "Where a laptop gives up");

  const vs = [
    ["Volume", "~600 M+ pings for one month; archive spans 20 years of global traffic"],
    ["Velocity", "continuous worldwide broadcasts; replayed as a live 10-30 s micro-batch stream"],
    ["Variety", "positional CSV + static vessel metadata + graph structure + geo serving"],
    ["Veracity", "malformed rows, duplicate reports, spoofed IDs - cleaning is a first-class stage"],
    ["Value", "dark-ship alerts, ranked ports, vessel dossiers - intelligence, not charts"],
  ];
  vs.forEach((v, i) => {
    const y = 1.42 + i * 0.62;
    s.addText(v[0], { x: 0.55, y, w: 1.15, h: 0.52, fontFace: HEAD, fontSize: 13.5, bold: true, color: TEAL, valign: "middle", margin: 0 });
    s.addText(v[1], { x: 1.75, y, w: 3.9, h: 0.52, fontFace: BODY, fontSize: 10, color: INK, valign: "middle", margin: 0 });
    if (i < 4) s.addShape("line", { x: 0.55, y: y + 0.57, w: 5.1, h: 0, line: { color: "E3E8EA", width: 0.75 } });
  });

  card(s, 6.0, 1.42, 3.45, 2.5, NAVY);
  s.addText("The honest baseline", { x: 6.22, y: 1.58, w: 3.0, h: 0.3, fontFace: BODY, fontSize: 11.5, bold: true, color: WHITE, margin: 0 });
  s.addText("Single-node pandas on the month: ~60+ GB RAM just to hold the columns, single-threaded per-vessel sorts, no fault tolerance if a stage dies at hour three.", {
    x: 6.22, y: 1.92, w: 3.05, h: 1.15, fontFace: BODY, fontSize: 9.8, color: "C9DDE8", margin: 0,
  });
  s.addText("We will time this baseline on the sample and report it next to the Spark numbers.", {
    x: 6.22, y: 3.1, w: 3.05, h: 0.7, fontFace: BODY, fontSize: 9.5, italic: true, color: "8FB3C7", margin: 0,
  });

  card(s, 6.0, 4.1, 3.45, 0.95, TEAL_TINT);
  s.addText([
    { text: "Skew is the hidden villain. ", options: { bold: true, color: TEAL } },
    { text: "One ferry emits thousands of pings/day - combiners and custom partitioners are not cosmetic here.", options: { color: INK } },
  ], { x: 6.22, y: 4.2, w: 3.05, h: 0.78, fontFace: BODY, fontSize: 9.6, margin: 0 });
  s.addNotes("5 Vs each tied to a number from OUR dataset, then the pandas baseline promise, then skew - the teaser for the combiner/partitioner story in Unit 1.");
}

// ============================================================ SLIDE 5: PIPELINE
{
  const s = pres.addSlide();
  lightBase(s, "4 · Planned pipeline", "Lambda architecture: batch truth, speed alarms");

  const laneY = { batch: 1.5, speed: 2.98, serve: 4.28 };
  const box = (x, y, w, h, txt, fill, fg, sub) => {
    card(s, x, y, w, h, fill);
    s.addText(sub ? [
      { text: txt + "\n", options: { bold: true, fontSize: 9.5, color: fg } },
      { text: sub, options: { fontSize: 7.8, color: fg === WHITE ? "B9CFDD" : MUTED } },
    ] : txt, { x: x + 0.06, y: y + 0.03, w: w - 0.12, h: h - 0.06, fontFace: BODY, fontSize: 9.5, bold: !sub, color: fg, valign: "middle", align: "center", margin: 0 });
  };
  const arrow = (x, y, w) => s.addShape("line", { x, y, w, h: 0, line: { color: "9AA7AE", width: 1.5, endArrowType: "triangle" } });

  s.addText("BATCH LAYER", { x: 0.55, y: laneY.batch - 0.31, w: 3, h: 0.25, fontFace: BODY, fontSize: 9, bold: true, color: MUTED, charSpacing: 2, margin: 0 });
  box(0.55, laneY.batch, 1.28, 1.06, "DMA zips", TEAL_TINT, INK, "S3 download");
  arrow(1.87, laneY.batch + 0.53, 0.3);
  box(2.2, laneY.batch, 1.5, 1.06, "HDFS", "DDE8EA", INK, "/darkfleet/raw");
  arrow(3.73, laneY.batch + 0.53, 0.3);
  box(4.06, laneY.batch, 1.62, 1.06, "MapReduce clean", "CFE0E4", INK, "mapper-combiner-\npartitioner-sort");
  arrow(5.72, laneY.batch + 0.53, 0.3);
  box(6.05, laneY.batch, 1.55, 1.06, "RDD detectors", "CFE0E4", INK, "gap-loiter-speed");
  arrow(7.65, laneY.batch + 0.53, 0.3);
  box(7.98, laneY.batch, 1.48, 1.06, "SQL + MLlib", "CFE0E4", INK, "windows-SVM-LR");

  s.addText("SPEED LAYER", { x: 0.55, y: laneY.speed - 0.31, w: 3, h: 0.25, fontFace: BODY, fontSize: 9, bold: true, color: RED, charSpacing: 2, margin: 0 });
  box(0.55, laneY.speed, 1.9, 1.0, "Replay server", "FBEBEB", INK, "socket - real day");
  arrow(2.5, laneY.speed + 0.5, 0.3);
  box(2.84, laneY.speed, 2.1, 1.0, "Spark Streaming", "F6DADA", INK, "stateful - checkpoint");
  arrow(5.0, laneY.speed + 0.5, 0.3);
  box(5.34, laneY.speed, 2.2, 1.0, "DARK-SHIP ALERT", RED, WHITE, "< 30 s from silence");

  s.addText("SERVING LAYER", { x: 0.55, y: laneY.serve - 0.31, w: 3, h: 0.25, fontFace: BODY, fontSize: 9, bold: true, color: MUTED, charSpacing: 2, margin: 0 });
  box(0.55, laneY.serve, 2.4, 0.92, "MongoDB", "DDE8EA", INK, "dossiers - 2dsphere geo");
  arrow(3.0, laneY.serve + 0.46, 0.3);
  box(3.34, laneY.serve, 2.2, 0.92, "GraphX", "CFE0E4", INK, "PageRank - components");
  arrow(5.59, laneY.serve + 0.46, 0.3);
  box(5.93, laneY.serve, 2.0, 0.92, "Alerts + reports", "F6F7F9", INK, "demo assets");

  // unit badges along the top right
  unitBadge(s, 8.1, 0.42, "U1", NAVY);
  unitBadge(s, 8.5, 0.42, "U2", TEAL);
  unitBadge(s, 8.9, 0.42, "U3", "3A7CA5");
  unitBadge(s, 9.3, 0.42, "U4", "5B8C5A");
  s.addText("every stage maps to a syllabus unit", { x: 7.4, y: 0.86, w: 2.3, h: 0.2, fontFace: BODY, fontSize: 7.5, color: MUTED, align: "right", margin: 0 });

  // cross-layer flows
  s.addShape("line", { x: 8.72, y: laneY.batch + 1.06, w: 0, h: laneY.speed - laneY.batch - 1.06 + 0.5 - 1.06, line: { color: "C3CDD2", width: 1, dashType: "dash" } });
  s.addNotes("Walk left to right: raw truth computed in batch (recomputable), alarms in the speed layer (latency), Mongo serves both. GraphX fed by batch port calls. Same job in MR vs RDD vs DataFrame powers the benchmark study.");
}

// ============================================================ SLIDE 6: TOOLS & UNITS
{
  const s = pres.addSlide();
  lightBase(s, "5 · Tools and units covered", "Every tool earns its place");

  const rows = [
    ["U1", NAVY, "Hadoop & MapReduce", "HDFS storage + fsck evidence · classic MR clean job: mapper, combiner (real skew), custom MMSI partitioner, secondary sort · distributed archive search · Scala functional foundations (HOFs, tail recursion, ConsList)"],
    ["U2", TEAL, "Spark Core / RDDs", "pair RDDs, groupByKey vs reduceByKey, joins · lineage + task-kill recovery demo · cache() persistence benchmark · MR-template job as transformations"],
    ["U3", "3A7CA5", "Spark SQL & MLlib", "DataFrames + typed Datasets · lead/lag window functions build tracks · star schema (voyages fact) · bi-class SVM + logistic regression, class-weighted, 70/30 split"],
    ["U4", "5B8C5A", "Streaming - GraphX - MongoDB", "stateful DStreams + checkpointing · PageRank + connected components + subgraph · geo-indexed dossiers, $near / $geoWithin, aggregation pipelines"],
  ];
  rows.forEach((r, i) => {
    const y = 1.42 + i * 0.83;
    card(s, 0.55, y, 8.9, 0.73, i % 2 ? "F6F7F9" : TEAL_TINT);
    unitBadge(s, 0.75, y + 0.2, r[0], r[1]);
    s.addText(r[2], { x: 1.3, y: y + 0.07, w: 2.15, h: 0.6, fontFace: BODY, fontSize: 11, bold: true, color: NAVY, valign: "middle", margin: 0 });
    s.addText(r[3], { x: 3.5, y: y + 0.06, w: 5.8, h: 0.62, fontFace: BODY, fontSize: 8.7, color: INK, valign: "middle", margin: 0 });
  });

  s.addText("Wide transformations explicitly demonstrated and explained in the report: groupBy, join (tracks x vessel registry), reduceByKey.   Full topic matrix: 54/54 syllabus topics, ~80% in code (SYLLABUS_COVERAGE_MAP.md in the repo).", {
    x: 0.55, y: 4.85, w: 8.9, h: 0.5, fontFace: BODY, fontSize: 9.5, color: MUTED, margin: 0,
  });
  s.addNotes("This is the compliance slide: handout Section 2 rules satisfied - HDFS storage, MapReduce AND Spark, Unit-4 extras (Mongo, streaming, graph).");
}

// ============================================================ SLIDE 7: EVALUATION
{
  const s = pres.addSlide();
  lightBase(s, "6 · Evaluation plan", "Baselines, imbalance, and honest numbers");

  s.addText("Detection quality", { x: 0.55, y: 1.4, w: 4.3, h: 0.28, fontFace: BODY, fontSize: 12.5, bold: true, color: NAVY, margin: 0 });
  const det = [
    "Two baselines: majority-class AND rule-only detector (no ML) - the bar to clear",
    "Metrics: precision, recall, F1, PR-AUC (accuracy explicitly rejected - dark ships are <5% of vessels)",
    "Class imbalance: weightCol on both classifiers; stratified split reported",
    "Ground truth: deterministic gap/loitering events + injected synthetic dark-gap & spoofing trajectories",
  ];
  det.forEach((t, i) => {
    const y = 1.74 + i * 0.72;
    card(s, 0.55, y, 4.3, 0.62, "F6F7F9", "D8DEE2");
    s.addText(t, { x: 0.73, y: y + 0.05, w: 3.98, h: 0.52, fontFace: BODY, fontSize: 9.4, color: INK, valign: "middle", margin: 0 });
  });

  s.addText("Systems & scalability", { x: 5.15, y: 1.4, w: 4.3, h: 0.28, fontFace: BODY, fontSize: 12.5, bold: true, color: NAVY, margin: 0 });
  const sys = [
    "Runtime vs input size: 1 day -> 1 week -> 1 month (table + plot)",
    "Same job three ways: classic MR vs RDD vs DataFrame",
    "cache() speedup + combiner shuffle-volume reduction, with Spark UI / YARN UI screenshots per stage",
    "Streaming: end-to-end alert latency, target < 30 s from silence onset",
  ];
  sys.forEach((t, i) => {
    const y = 1.74 + i * 0.72;
    card(s, 5.15, y, 4.3, 0.62, TEAL_TINT);
    s.addText(t, { x: 5.33, y: y + 0.05, w: 3.98, h: 0.52, fontFace: BODY, fontSize: 9.4, color: INK, valign: "middle", margin: 0 });
  });

  s.addText("Success = detectors running over 100 M+ real pings, models beating both baselines on PR-AUC, alerts firing live in the replay, and a size-vs-time table in the report.", {
    x: 0.55, y: 4.78, w: 8.9, h: 0.5, fontFace: BODY, fontSize: 10, italic: true, color: TEAL, margin: 0,
  });
  s.addNotes("Emphasize: we know accuracy is the wrong metric here; the handout explicitly warns about imbalanced-data accuracy traps.");
}

// ============================================================ SLIDE 8: WORK SPLIT & SCHEDULE
{
  const s = pres.addSlide();
  lightBase(s, "7 · Work split & schedule", "Locked to the handout calendar");

  const members = [
    ["Sanaith Reddy", "ingestion, HDFS + MapReduce, repo hygiene"],
    ["(teammate 2)", "Spark SQL + MLlib + evaluation"],
    ["(teammate 3)", "streaming + MongoDB + demo assets"],
    ["(teammate 4)", "GraphX + benchmarks + report"],
  ];
  members.forEach((m, i) => {
    const y = 1.42 + i * 0.78;
    card(s, 0.55, y, 4.35, 0.68, i === 0 ? TEAL_TINT : "F6F7F9", i === 0 ? undefined : "D8DEE2");
    s.addText(m[0], { x: 0.75, y: y + 0.06, w: 1.7, h: 0.56, fontFace: BODY, fontSize: 10.5, bold: true, color: NAVY, valign: "middle", margin: 0 });
    s.addText(m[1], { x: 2.5, y: y + 0.06, w: 2.3, h: 0.56, fontFace: BODY, fontSize: 9.2, color: INK, valign: "middle", margin: 0 });
  });
  s.addText("Each member commits to their modules from week 1 (handout: visible Git history per member).", {
    x: 0.55, y: 4.62, w: 4.35, h: 0.5, fontFace: BODY, fontSize: 9, color: MUTED, margin: 0,
  });

  const miles = [
    ["Dec 15-19", "Zeroth review", "this proposal - repo scaffolded & pushed", true],
    ["Dec 28-Jan 10", "Data & pipeline check", "day + week data in HDFS, MR clean, first aggregates", false],
    ["Jan 25-30", "Mid-review (15 min)", "architecture, literature, preprocessing, detectors done", false],
    ["Mar 1-15", "Final demo + viva", "ML comparison, GraphX, live streaming demo, 10-15 p report", false],
  ];
  // vertical timeline
  s.addShape("line", { x: 5.62, y: 1.55, w: 0, h: 3.35, line: { color: "D8DEE2", width: 1.5 } });
  miles.forEach((m, i) => {
    const y = 1.5 + i * 0.92;
    s.addShape("ellipse", { x: 5.54, y: y + 0.1, w: 0.17, h: 0.17, fill: { color: m[3] ? RED : TEAL }, line: { color: WHITE, width: 1 } });
    s.addText([
      { text: m[0] + "   ", options: { bold: true, color: m[3] ? RED : TEAL, fontSize: 10 } },
      { text: m[1], options: { bold: true, color: NAVY, fontSize: 10.5 } },
      { text: "\n" + m[2], options: { color: INK, fontSize: 8.8 } },
    ], { x: 5.88, y: y - 0.04, w: 3.55, h: 0.85, fontFace: BODY, margin: 0, valign: "top" });
  });
  s.addNotes("Fill teammate names before presenting. Red dot = where we are. Every date comes straight from the handout Section 3 - no drift.");
}

// ============================================================ SLIDE 9: RISKS
{
  const s = pres.addSlide();
  s.background = { color: NAVY };
  radar(s, 9.0, 5.1, 0.75, "27496D");
  s.addText("8 · RISKS & BACKUP PLAN", { x: 0.55, y: 0.35, w: 8.9, h: 0.3, fontFace: BODY, fontSize: 10.5, bold: true, color: "8FB3C7", charSpacing: 3, margin: 0 });
  s.addText("What could go wrong, and what we do about it", { x: 0.55, y: 0.62, w: 8.9, h: 0.55, fontFace: HEAD, fontSize: 24, bold: true, color: WHITE, margin: 0 });

  const risks = [
    ["Hardware / Docker OOM", "Prototype on the 1-day sample first; raise YARN / Docker memory limits explicitly (handout pitfall); run batch and streaming stages sequentially, not concurrently."],
    ["Scarce ground-truth labels", "Deterministic gap/loitering events + controlled synthetic anomaly injection (dark gaps, spoofed pings) give supervised evaluation despite rarity of true dark ships."],
    ["Dataset scale vs disk", "Week-scale (~4 GB) is the committed deliverable; day-scale (0.6 GB) always works; month attempted on the lab server only if hardware allows."],
    ["Scope creep / late integration", "MVP = Units 1-3 + MongoDB (mandatory core); GraphX and streaming are cleanly modularised. End-to-end crude run already exists in week 1 - integration is never left to the end."],
  ];
  risks.forEach((r, i) => {
    const x = 0.55 + (i % 2) * 4.55, y = 1.42 + Math.floor(i / 2) * 1.62;
    card(s, x, y, 4.35, 1.5, NAVY2);
    s.addText(r[0], { x: x + 0.2, y: y + 0.1, w: 3.95, h: 0.3, fontFace: BODY, fontSize: 11, bold: true, color: WHITE, margin: 0 });
    s.addText(r[1], { x: x + 0.2, y: y + 0.42, w: 3.95, h: 1.0, fontFace: BODY, fontSize: 9, color: "C9DDE8", margin: 0 });
  });

  s.addText("Repo: github.com/Sainath-Reddy7/dark-fleet-radar  ·  scaffold, ingestion, detectors & scripts already pushed", {
    x: 0.55, y: 4.95, w: 8.9, h: 0.3, fontFace: BODY, fontSize: 9.5, color: "6E8CA3", margin: 0,
  });
  s.addNotes("Close with confidence: risks named, mitigations concrete, and the repo already shows working code - not just slides.");
}

pres.writeFile({ fileName: "docs/proposal-deck.pptx" }).then(() => console.log("deck written"));
